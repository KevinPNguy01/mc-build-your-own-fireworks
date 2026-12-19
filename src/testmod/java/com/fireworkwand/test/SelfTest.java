package com.fireworkwand.test;

import com.fireworkwand.BuildShape;
import com.fireworkwand.BuildShapes;
import com.fireworkwand.FireworkWand;
import com.fireworkwand.client.ClientConfig;
import com.fireworkwand.WandSelection;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.function.Consumer;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.core.BlockPos;
import net.minecraft.core.GlobalPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.projectile.FireworkRocketEntity;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.item.component.FireworkExplosion;
import net.minecraft.world.item.component.Fireworks;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.phys.Vec3;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Dev-only end-to-end test, run with {@code ./gradlew runSelftest}. Creates a flat creative world, builds test
 * structures, selects them with a wand, runs /fireworkstar, crafts real rockets through the recipe manager,
 * launches them and takes screenshots. Never ships in the mod jar.
 */
public class SelfTest implements ClientModInitializer {
	private static final Logger LOG = LoggerFactory.getLogger("FW-SELFTEST");
	private static final String WORLD = "fwselftest";

	private int phase = 0;
	private int ticks = 0;
	private int failures = 0;
	private BlockPos origin;
	private Vec3 lastRocketPos;
	private int rocketTick = -1;
	/** Ticks a scenario runs from launch (show-style shapes hold for about 5 seconds). */
	private static final int END_TICK = 150;
	/** How far the far scenario launches, in blocks. */
	private static final int FAR = 400;
	private long farSparksBefore;
	private String shotPrefix;
	private final List<Runnable> afterRocket = new ArrayList<>();

	@Override
	public void onInitializeClient() {
		if (!Boolean.getBoolean("fireworkwand.selftest")) return;
		ClientTickEvents.END_CLIENT_TICK.register(this::tick);
	}

	private int totalTicks = 0;

	private void tick(Minecraft mc) {
		mc.options.pauseOnLostFocus = false;
		// Vanilla drops to 30 FPS after a minute without input; that would hide real performance numbers.
		if (mc.options.inactivityFpsLimit().get() != net.minecraft.client.InactivityFpsLimit.MINIMIZED) {
			mc.options.inactivityFpsLimit().set(net.minecraft.client.InactivityFpsLimit.MINIMIZED);
		}
		// Uncapped, so the logged FPS shows what build fireworks cost.
		if (mc.options.enableVsync().get()) mc.options.enableVsync().set(false);
		if (mc.options.framerateLimit().get() != 260) mc.options.framerateLimit().set(260);
		// Never hang: give up after 3 minutes of game time.
		if (++totalTicks > 9000 && phase < 4) {
			LOG.info("FAIL timed out in phase {}", phase);
			LOG.info("SELFTEST DONE failures={}", failures + 1);
			mc.stop();
			return;
		}
		switch (phase) {
			case 0 -> {
				// First launch shows the accessibility onboarding screen instead of the title screen: skip it.
				if (mc.options.onboardAccessibility) {
					mc.options.onboardAccessibility = false;
					mc.options.save();
				}
				if (mc.gui.overlay() == null && mc.gui.screen() != null && mc.level == null) {
					phase = 1;
					// Always start from a fresh world: reopening an old one can stop on a confirmation screen.
					if (mc.getLevelSource().levelExists(WORLD)) {
						try (var access = mc.getLevelSource().createAccess(WORLD)) {
							access.deleteLevel();
						} catch (java.io.IOException e) {
							LOG.info("FAIL could not delete the old test world: {}", e.toString());
						}
					}
					LevelSettings settings = new LevelSettings(WORLD, GameType.CREATIVE,
							new LevelSettings.DifficultySettings(Difficulty.PEACEFUL, false, false), true, WorldDataConfiguration.DEFAULT);
					mc.createWorldOpenFlows().createFreshLevel(WORLD, settings, new WorldOptions(12345L, false, false),
							WorldPresets::createTestWorldDimensions, new TitleScreen());
				}
			}
			case 1 -> {
				if (mc.player != null && mc.level != null && mc.getSingleplayerServer() != null) {
					ticks++;
					if (ticks > 60) {
						phase = 2;
						ticks = 0;
						setup(mc);
					}
				}
			}
			case 2 -> {
				ticks++;
				lookAt(mc, Vec3.atCenterOf(origin.offset(0, 5, -10)));
				if (ticks == 30) shot(mc, "01_selection");
				if (ticks == 35) {
					makeStarsAndLaunch(mc);
					phase = 3;
					ticks = 0;
				}
			}
			case 3 -> followRocket(mc);
			case 4 -> {
				ticks++;
				if (ticks == 20) {
					LOG.info("SELFTEST DONE failures={}", failures);
					mc.stop();
				}
			}
			default -> {
			}
		}
	}

	private ServerPlayer serverPlayer(Minecraft mc) {
		return mc.getSingleplayerServer().getPlayerList().getPlayer(mc.player.getUUID());
	}

	private void onServer(Minecraft mc, Consumer<ServerPlayer> task) {
		MinecraftServer server = mc.getSingleplayerServer();
		server.executeBlocking(() -> task.accept(serverPlayer(mc)));
	}

	private void command(ServerPlayer player, String cmd) {
		LOG.info("/{}", cmd);
		player.level().getServer().getCommands().performPrefixedCommand(player.createCommandSourceStack(), cmd);
	}

	/** Runs a client command (like typing it in chat) on the client thread. */
	private void clientCommand(Minecraft mc, String cmd) {
		LOG.info("client /{}", cmd);
		mc.player.connection.sendCommand(cmd);
	}

	private void setSparkSize(Minecraft mc, ClientConfig.SparkSize size) {
		clientCommand(mc, "fireworkwand sparksize " + size.id());
		check("spark size set to " + size.id() + " by client command", ClientConfig.sparkSize() == size);
	}

	private void setup(Minecraft mc) {
		// Sparks are vanilla-sized unless a scenario asks otherwise.
		setSparkSize(mc, ClientConfig.SparkSize.VANILLA);
		onServer(mc, player -> {
			ServerLevel level = player.level();
			command(player, "time set midnight");
			command(player, "weather clear");
			origin = player.blockPosition();
			player.connection.teleport(origin.getX() + 0.5, origin.getY(), origin.getZ() + 0.5, 180F, 0F);

			// A pixel heart on a wall 10 blocks north: red with a pink highlight, white outline.
			String[] heart = {
					"..WWW...WWW..",
					".WRRRW.WRRRW.",
					"WRPPRRWRRRRRW",
					"WRPRRRRRRRRRW",
					"WRRRRRRRRRRRW",
					".WRRRRRRRRRW.",
					"..WRRRRRRRW..",
					"...WRRRRRW...",
					"....WRRRW....",
					".....WRW.....",
					"......W......"};
			BlockPos wallMin = origin.offset(-6, 1, -10);
			for (int row = 0; row < heart.length; row++) {
				for (int col = 0; col < heart[row].length(); col++) {
					BlockState state = switch (heart[row].charAt(col)) {
						case 'W' -> Blocks.WOOL.pick(net.minecraft.world.item.DyeColor.WHITE).defaultBlockState();
						case 'R' -> Blocks.WOOL.pick(net.minecraft.world.item.DyeColor.RED).defaultBlockState();
						case 'P' -> Blocks.WOOL.pick(net.minecraft.world.item.DyeColor.PINK).defaultBlockState();
						default -> Blocks.AIR.defaultBlockState();
					};
					level.setBlockAndUpdate(wallMin.offset(col, heart.length - 1 - row, 0), state);
				}
			}

			// A small 3D house 12 blocks east: cobblestone walls, oak planks roof, glass windows, grass lawn.
			BlockPos h = origin.offset(12, 1, -10);
			for (int x = 0; x < 7; x++) for (int z = 0; z < 7; z++) {
				level.setBlockAndUpdate(h.offset(x, -1, z), Blocks.GRASS_BLOCK.defaultBlockState());
				for (int y = 0; y < 4; y++) {
					boolean wall = x == 1 || x == 5 || z == 1 || z == 5;
					boolean inside = x >= 1 && x <= 5 && z >= 1 && z <= 5;
					if (inside && wall) {
						boolean window = y == 1 && (x == 3 || z == 3);
						level.setBlockAndUpdate(h.offset(x, y, z), window ? Blocks.GLASS.defaultBlockState() : Blocks.COBBLESTONE.defaultBlockState());
					}
				}
				if (x >= 1 && x <= 5 && z >= 1 && z <= 5) level.setBlockAndUpdate(h.offset(x, 4, z), Blocks.OAK_PLANKS.defaultBlockState());
			}
			level.setBlockAndUpdate(h.offset(3, 5, 3), Blocks.GOLD_BLOCK.defaultBlockState());

			ItemStack wand = new ItemStack(FireworkWand.FIREWORK_WAND);
			wand.set(FireworkWand.WAND_SELECTION, new WandSelection(
					Optional.of(GlobalPos.of(level.dimension(), wallMin)),
					Optional.of(GlobalPos.of(level.dimension(), wallMin.offset(heart[0].length() - 1, heart.length - 1, 0)))));
			player.setItemInHand(InteractionHand.MAIN_HAND, wand);
		});
	}

	private void makeStarsAndLaunch(Minecraft mc) {
		onServer(mc, player -> {
			ServerLevel level = player.level();
			// 1. Heart star via the real command (surface mode, auto scale).
			command(player, "fireworkstar");
			ItemStack heartStar = takeStar(player);
			check("heart star has build shape", heartStar != null && heartStar.has(FireworkWand.BUILD_SHAPE));
			if (heartStar == null) return;
			BuildShape heart = heartStar.get(FireworkWand.BUILD_SHAPE);
			LOG.info("heart shape: {}", heart);
			check("heart voxel count 91", heart.voxelCount() == 91);
			check("heart is 13 wide, 11 tall, 1 deep", heart.sizeX() == 13 && heart.sizeY() == 11 && heart.sizeZ() == 1);

			// 2. House star, all blocks, scale 1.
			BlockPos h = origin.offset(12, 0, -10);
			ItemStack wand = player.getMainHandItem();
			wand.set(FireworkWand.WAND_SELECTION, new WandSelection(
					Optional.of(GlobalPos.of(level.dimension(), h)),
					Optional.of(GlobalPos.of(level.dimension(), h.offset(6, 6, 6)))));
			command(player, "fireworkstar 1 all");
			ItemStack houseStar = takeStar(player);
			check("house star exists", houseStar != null);
			command(player, "fireworkstar 1");
			ItemStack houseSurface = takeStar(player);
			if (houseStar == null || houseSurface == null) return;
			LOG.info("house all={} surface={}", houseStar.get(FireworkWand.BUILD_SHAPE), houseSurface.get(FireworkWand.BUILD_SHAPE));
			check("hollow house: surface keeps all blocks",
					houseSurface.get(FireworkWand.BUILD_SHAPE).voxelCount() == houseStar.get(FireworkWand.BUILD_SHAPE).voxelCount());

			// Solid 5x5x5 stone cube: 125 blocks, 98 on the surface.
			BlockPos c = origin.offset(-20, 1, -10);
			for (int x = 0; x < 5; x++) for (int y = 0; y < 5; y++) for (int z = 0; z < 5; z++)
				level.setBlockAndUpdate(c.offset(x, y, z), Blocks.STONE.defaultBlockState());
			wand.set(FireworkWand.WAND_SELECTION, new WandSelection(
					Optional.of(GlobalPos.of(level.dimension(), c)), Optional.of(GlobalPos.of(level.dimension(), c.offset(4, 4, 4)))));
			command(player, "fireworkstar all");
			ItemStack cubeAll = takeStar(player);
			command(player, "fireworkstar");
			ItemStack cubeSurface = takeStar(player);
			check("solid cube: all=125", cubeAll != null && cubeAll.get(FireworkWand.BUILD_SHAPE).voxelCount() == 125);
			check("solid cube: surface=98", cubeSurface != null && cubeSurface.get(FireworkWand.BUILD_SHAPE).voxelCount() == 98);

			// Clear everything so nothing blocks the view of the explosions.
			for (int x = -22; x <= 22; x++) for (int y = 0; y <= 12; y++) for (int z = -18; z <= -2; z++)
				level.setBlockAndUpdate(origin.offset(x, y, z), Blocks.AIR.defaultBlockState());

			// 3. Fade via the vanilla recipe, trail + twinkle via ours: build shape must survive both.
			ItemStack fadedHeart = craft(level, heartStar, new ItemStack(Items.DYE.pick(net.minecraft.world.item.DyeColor.YELLOW)));
			check("fade recipe keeps build shape", fadedHeart.has(FireworkWand.BUILD_SHAPE)
					&& !fadedHeart.get(DataComponents.FIREWORK_EXPLOSION).fadeColors().isEmpty());
			ItemStack fxHouse = craft(level, houseSurface, new ItemStack(Items.DIAMOND), new ItemStack(Items.GLOWSTONE_DUST));
			FireworkExplosion fx = fxHouse.get(DataComponents.FIREWORK_EXPLOSION);
			check("effects recipe adds trail + twinkle and keeps shape",
					fxHouse.has(FireworkWand.BUILD_SHAPE) && fx != null && fx.hasTrail() && fx.hasTwinkle());
			ItemStack trailOnly = craft(level, heartStar, new ItemStack(Items.DIAMOND));

			// 4. Rockets through the real rocket recipe.
			ItemStack rocketA = craft(level, new ItemStack(Items.PAPER), new ItemStack(Items.GUNPOWDER), fadedHeart);
			BuildShapes shapesA = rocketA.get(FireworkWand.BUILD_SHAPES);
			check("rocket A carries the heart", shapesA != null && shapesA.forExplosion(0).isPresent());

			ItemStack vanillaStar = new ItemStack(Items.FIREWORK_STAR);
			vanillaStar.set(DataComponents.FIREWORK_EXPLOSION, new FireworkExplosion(FireworkExplosion.Shape.SMALL_BALL,
					it.unimi.dsi.fastutil.ints.IntList.of(0x3887FE), it.unimi.dsi.fastutil.ints.IntList.of(), false, false));
			ItemStack rocketB = craft(level, new ItemStack(Items.PAPER), new ItemStack(Items.GUNPOWDER), vanillaStar, fxHouse);
			BuildShapes shapesB = rocketB.get(FireworkWand.BUILD_SHAPES);
			check("rocket B: explosion 0 vanilla, 1 house",
					shapesB != null && shapesB.forExplosion(0).isEmpty() && shapesB.forExplosion(1).isPresent()
							&& rocketB.get(DataComponents.FIREWORKS).explosions().size() == 2);

			ItemStack rocketC = craft(level, new ItemStack(Items.PAPER), new ItemStack(Items.GUNPOWDER), trailOnly);

			for (ItemStack s : List.of(heartStar, fxHouse, rocketB)) {
				for (var line : s.getTooltipLines(Item.TooltipContext.of(level), player, TooltipFlag.NORMAL)) {
					LOG.info("tooltip [{}] {}", s.getItem(), line.getString());
				}
			}

			// Launch A now, C and B after each other once the previous one has gone off.
			launch(level, rocketA, "02_heart");
			afterRocket.add(() -> onServer(mc, p -> launch(p.level(), rocketC, "03_heart_trail")));
			afterRocket.add(() -> onServer(mc, p -> launch(p.level(), rocketB, "04_house_mixed")));
			queueScenarios(mc);
		});
	}

	// ---- Larger builds, scales and animals -------------------------------------------------------------

	private final java.util.Map<String, TestScenes.Box> built = new java.util.HashMap<>();

	private TestScenes.Box build(ServerLevel level, String key) {
		return built.computeIfAbsent(key, k -> switch (k) {
			case "pig" -> TestScenes.pig(level, origin.offset(-60, 0, 30));
			case "panda" -> TestScenes.panda(level, origin.offset(-25, 0, 30));
			case "fox" -> TestScenes.fox(level, origin.offset(10, 0, 30));
			case "whale" -> TestScenes.whale(level, origin.offset(60, 0, 30));
			case "castle" -> TestScenes.castle(level, origin.offset(-24, 0, 70));
			case "landscape" -> TestScenes.landscape(level, origin.offset(-80, 0, 150));
			case "toobig" -> TestScenes.tooBig(level, origin.offset(-55, 60, 20));
			default -> throw new IllegalArgumentException(k);
		});
	}

	/** Selects a build, runs the command and returns the star (or null if the command refused). */
	private ItemStack starFor(ServerPlayer player, String key, String args) {
		ServerLevel level = player.level();
		TestScenes.Box box = build(level, key);
		player.getMainHandItem().set(FireworkWand.WAND_SELECTION, new WandSelection(
				Optional.of(GlobalPos.of(level.dimension(), box.min())), Optional.of(GlobalPos.of(level.dimension(), box.max()))));
		player.setYRot(180F); // look north, so the south side (the animals' profile) is the front
		long t0 = System.nanoTime();
		command(player, ("fireworkstar " + args).trim());
		long ms = (System.nanoTime() - t0) / 1_000_000;
		ItemStack star = takeStar(player);
		BlockPos size = box.max().subtract(box.min()).offset(1, 1, 1);
		LOG.info("scene {} [{}] selection {}x{}x{}: {} in {} ms", key, args, size.getX(), size.getY(), size.getZ(),
				star == null ? "no star" : star.get(FireworkWand.BUILD_SHAPE), ms);
		return star;
	}

	private void scenario(Minecraft mc, String name, String key, String args, int distance, boolean trail, boolean twinkle) {
		scenario(mc, name, key, args, distance, trail, twinkle, ClientConfig.SparkSize.VANILLA);
	}

	private void scenario(Minecraft mc, String name, String key, String args, int distance, boolean trail, boolean twinkle,
			ClientConfig.SparkSize sparkSize) {
		afterRocket.add(() -> {
			if (ClientConfig.sparkSize() != sparkSize) setSparkSize(mc, sparkSize);
			scenarioOnServer(mc, name, key, args, distance, trail, twinkle);
		});
	}

	/**
	 * A scenario with client settings changed first ({@code "style classic"}: {@code /fireworkwand style classic}) and
	 * put back after (the second list).
	 */
	private void scenario(Minecraft mc, String name, String key, String args, int distance, boolean trail, boolean twinkle,
			List<String> settings, List<String> restore) {
		afterRocket.add(() -> {
			for (String s : settings) clientCommand(mc, "fireworkwand " + s);
			scenarioOnServer(mc, name, key, args, distance, trail, twinkle);
		});
		afterRocket.add(() -> {
			for (String s : restore) clientCommand(mc, "fireworkwand " + s);
			rocketTick = END_TICK - 1; // nothing to launch: move on
		});
	}

	private void scenarioOnServer(Minecraft mc, String name, String key, String args, int distance, boolean trail, boolean twinkle) {
		onServer(mc, player -> {
			ItemStack star = starFor(player, key, args);
			check(name + ": star made", star != null);
			if (star == null) {
				rocketTick = END_TICK - 1; // skip to the next scenario
				return;
			}
			ServerLevel level = player.level();
			if (trail || twinkle) {
				List<ItemStack> in = new ArrayList<>(List.of(star));
				if (trail) in.add(new ItemStack(Items.DIAMOND));
				if (twinkle) in.add(new ItemStack(Items.GLOWSTONE_DUST));
				star = craft(level, in.toArray(ItemStack[]::new));
			}
			ItemStack rocket = craft(level, new ItemStack(Items.PAPER), new ItemStack(Items.GUNPOWDER), star);
			check(name + ": rocket carries shape", rocket.has(FireworkWand.BUILD_SHAPES));
			launch(level, rocket, name, distance);
		});
	}

	private void queueScenarios(Minecraft mc) {
		scenario(mc, "10_pig_auto", "pig", "", 35, false, false);
		scenario(mc, "11_pig_scale0.5", "pig", "0.5", 25, false, false);
		scenario(mc, "12_pig_scale2", "pig", "2", 60, false, false);
		scenario(mc, "13_panda_trail", "panda", "", 35, true, false);
		scenario(mc, "13b_panda_plain", "panda", "", 35, false, false);
		scenario(mc, "14_fox_twinkle", "fox", "", 35, false, true);
		scenario(mc, "15_whale_scale1", "whale", "1", 70, false, false);
		scenario(mc, "16_castle_auto", "castle", "", 35, false, false);
		scenario(mc, "17_castle_truesize", "castle", "1", 85, false, false);
		scenario(mc, "18_landscape_scale0.25", "landscape", "0.25", 45, false, false);
		// The same builds with scaled sparks, the optional client setting.
		scenario(mc, "20_pig_auto_scaled", "pig", "", 35, false, false, ClientConfig.SparkSize.SCALED);
		scenario(mc, "21_panda_trail_scaled", "panda", "", 35, true, false, ClientConfig.SparkSize.SCALED);
		scenario(mc, "22_castle_auto_scaled", "castle", "", 35, false, false, ClientConfig.SparkSize.SCALED);
		// The other client settings, then back to the defaults.
		scenario(mc, "23_castle_classic", "castle", "", 35, false, false, List.of("style classic"), List.of("style show"));
		scenario(mc, "24_landscape_festival", "landscape", "0.25", 45, false, false, List.of("sparks festival"), List.of("sparks normal"));
		scenario(mc, "25_whale_vivid", "whale", "1", 70, false, false, List.of("colors vivid"), List.of("colors block"));
		// Far away: past the 160 blocks a rocket is tracked from, so only the server's build-burst message shows it.
		afterRocket.add(() -> {
			farSparksBefore = com.fireworkwand.client.BuildFireworkStarter.sparksMade();
			scenarioOnServer(mc, "30_castle_far", "castle", "3", FAR, false, false);
		});
		afterRocket.add(() -> {
			check("far burst (" + FAR + " blocks) reached the client",
					com.fireworkwand.client.BuildFireworkStarter.sparksMade() > farSparksBefore);
			rocketTick = END_TICK - 1;
		});
		afterRocket.add(() -> {
			setSparkSize(mc, ClientConfig.SparkSize.VANILLA); // leave the run directory on the default
			onServer(mc, player -> {
				ItemStack star = starFor(player, "toobig", "");
				check("110x30x110 solid block is refused", star == null);
				TestScenes.clear(player.level(), built.get("toobig"));
				// nothing to launch: move on
				rocketTick = END_TICK - 1;
			});
		});
	}

	private void launch(ServerLevel level, ItemStack rocket, String prefix) {
		launch(level, rocket, prefix, 30);
	}

	private void launch(ServerLevel level, ItemStack rocket, String prefix, int distance) {
		Fireworks fw = rocket.get(DataComponents.FIREWORKS);
		if (fw != null) rocket.set(DataComponents.FIREWORKS, new Fireworks(1, fw.explosions()));
		// a rocket only flies in a loaded chunk: keep a far launch site loaded, as a player standing there would
		int cz = (origin.getZ() - distance) >> 4;
		if (distance > 100) level.setChunkForced(origin.getX() >> 4, cz, true);
		FireworkRocketEntity entity = new FireworkRocketEntity(level, origin.getX() + 0.5, origin.getY() + 1, origin.getZ() - distance - 0.5, rocket);
		level.addFreshEntity(entity);
		shotPrefix = prefix;
		Minecraft.getInstance().execute(() -> {
			if (!Minecraft.getInstance().gui.hud.isHidden()) Minecraft.getInstance().gui.hud.toggle();
		});
		rocketTick = 0;
		// a far rocket isn't sent to the client: look where it will burst
		lastRocketPos = distance > 100 ? entity.position().add(0, 25, 0) : entity.position();
		LOG.info("launched {} at {}", prefix, entity.position());
	}

	private void followRocket(Minecraft mc) {
		if (rocketTick < 0) return;
		rocketTick++;
		FireworkRocketEntity rocket = null;
		for (Entity e : mc.level.entitiesForRendering()) {
			if (e instanceof FireworkRocketEntity r) rocket = r;
		}
		if (rocket != null) {
			lastRocketPos = rocket.position();
		}
		if (lastRocketPos != null) lookAt(mc, lastRocketPos);
		// every 6 ticks while the shape forms, then every 12 while it holds and thins out
		if (rocketTick >= 30 && (rocketTick <= 78 ? rocketTick % 6 == 0 : rocketTick <= 138 && rocketTick % 12 == 6)) {
			shot(mc, shotPrefix + "_" + rocketTick);
			LOG.info("particles at {} tick {}: {} fps={}", shotPrefix, rocketTick, mc.particleEngine.countParticles(), mc.getFps());
		}
		if (rocketTick == END_TICK) {
			rocketTick = -1;
			if (afterRocket.isEmpty()) {
				phase = 4;
				ticks = 0;
			} else {
				afterRocket.removeFirst().run();
			}
		}
	}

	private void lookAt(Minecraft mc, Vec3 target) {
		Vec3 eye = mc.player.getEyePosition();
		Vec3 d = target.subtract(eye);
		double horiz = Math.sqrt(d.x * d.x + d.z * d.z);
		mc.player.setYRot((float) (Math.toDegrees(Math.atan2(d.z, d.x)) - 90.0));
		mc.player.setXRot((float) -Math.toDegrees(Math.atan2(d.y, horiz)));
	}

	private ItemStack takeStar(ServerPlayer player) {
		var inv = player.getInventory();
		for (int i = 0; i < inv.getContainerSize(); i++) {
			ItemStack s = inv.getItem(i);
			if (s.is(Items.FIREWORK_STAR) && s.has(FireworkWand.BUILD_SHAPE)) {
				inv.setItem(i, ItemStack.EMPTY);
				return s;
			}
		}
		return null;
	}

	private ItemStack craft(ServerLevel level, ItemStack... items) {
		List<ItemStack> grid = new ArrayList<>(List.of(items));
		while (grid.size() < 9) grid.add(ItemStack.EMPTY);
		CraftingInput input = CraftingInput.of(3, 3, grid);
		Optional<RecipeHolder<net.minecraft.world.item.crafting.CraftingRecipe>> recipe =
				level.getServer().getRecipeManager().getRecipeFor(RecipeType.CRAFTING, input, level, (RecipeHolder<net.minecraft.world.item.crafting.CraftingRecipe>) null);
		if (recipe.isEmpty()) {
			check("recipe found for " + grid, false);
			return ItemStack.EMPTY;
		}
		ItemStack out = recipe.get().value().assemble(input);
		LOG.info("crafted {} via {}", out, recipe.get().id());
		return out;
	}

	private void check(String what, boolean ok) {
		if (!ok) failures++;
		LOG.info("{} {}", ok ? "PASS" : "FAIL", what);
	}

	private void shot(Minecraft mc, String name) {
		Screenshot.grab(mc.gameDirectory, "fw_" + name + ".png", mc.gameRenderer.mainRenderTarget(), 1, msg -> LOG.info("screenshot {}", name));
	}
}
