package com.fireworkwand.cine;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.mojang.blaze3d.platform.InputConstants;
import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.MouseHandler;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.ChatScreen;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.core.ClientAsset;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.PlayerModelType;
import net.minecraft.world.entity.player.PlayerSkin;
import net.minecraft.world.entity.projectile.FireworkRocketEntity;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * A shot played by a player ("demo" in the shot list) in first person, hands and screens showing: "ticks" are the keys held down in
 * every tick (w a s d, j jump, c sneak, r sprint) and where that should bring the player, "view" where the mouse points it
 * ([t, yaw, pitch]), and "events" the buttons pressed. The moving is the game's own, and so is all the mod does in it. cine/player.py
 * thinks it all out.
 *
 * <p>Events: {@code {"t": s, "do": ...}} with "hotbar" (n), "attack", "use", "command" (types "text" for "until" seconds, then enter
 * after "enter"), "close" (a screen), "click" (on "item" or "slot" number; "button" 1 is the right one; "quick" shift-clicks).
 */
final class Demo {
	private static final Logger LOG = LoggerFactory.getLogger("FW-CINE");
	private static final PlayerSkin SKIN = PlayerSkin.insecure(
			new ClientAsset.ResourceTexture(Identifier.parse("fireworkwand_cine:entity/player")), null, null, PlayerModelType.WIDE);

	private record Event(double t, String what, JsonObject o) {
	}

	private final List<Event> events = new ArrayList<>();
	private final JsonObject give;
	private final com.google.gson.JsonArray blocks, ticks;
	private final double[][] view;
	private int at;
	private double off;
	private int next, typed;
	private Event typing;
	/** The pointer on an open screen, in the screen's own units, and when it got there. */
	private double pointerX = -1, pointerY = -1, pointerSince;

	Demo(JsonObject o) {
		give = o.getAsJsonObject("give");
		blocks = o.getAsJsonArray("blocks");
		ticks = o.getAsJsonArray("ticks");
		var v0 = o.getAsJsonArray("view");
		view = new double[v0.size()][];
		for (int i = 0; i < view.length; i++) {
			var q = v0.get(i).getAsJsonArray();
			view[i] = new double[]{q.get(0).getAsDouble(), q.get(1).getAsDouble(), q.get(2).getAsDouble()};
		}
		for (JsonElement e : o.getAsJsonArray("events")) {
			JsonObject v = e.getAsJsonObject();
			events.add(new Event(v.get("t").getAsDouble(), v.get("do").getAsString(), v));
		}
		events.sort((a, b) -> Double.compare(a.t, b.t));
	}

	static PlayerSkin skin() {
		return SKIN;
	}

	/** On the server, before filming: a creative player with the things it needs ("give": inventory place to item or [item, n]), and "blocks" put back. */
	void dress(ServerPlayer p) {
		p.setGameMode(GameType.CREATIVE);
		p.getAbilities().flying = true;
		p.onUpdateAbilities();
		for (JsonElement e : blocks) {
			var b = e.getAsJsonArray();
			var s = BuiltInRegistries.BLOCK.getValue(Identifier.parse(b.get(3).getAsString())).defaultBlockState();
			if (b.size() > 4) s = s.setValue(net.minecraft.world.level.block.LightBlock.LEVEL, b.get(4).getAsInt());  // (a light block of that level)
			p.level().setBlock(new net.minecraft.core.BlockPos(b.get(0).getAsInt(), b.get(1).getAsInt(), b.get(2).getAsInt()), s, 3);
		}
		p.getInventory().clearContent();
		for (var e : give.entrySet()) {
			boolean many = e.getValue().isJsonArray();
			String id = many ? e.getValue().getAsJsonArray().get(0).getAsString() : e.getValue().getAsString();
			p.getInventory().setItem(Integer.parseInt(e.getKey()),
					new ItemStack(BuiltInRegistries.ITEM.getValue(Identifier.parse(id)), many ? e.getValue().getAsJsonArray().get(1).getAsInt() : 1));
		}
	}

	/** As filming starts: what the preparations left on the screen goes away. */
	void begin(Minecraft mc) {
		next = typed = at = 0;
		off = 0;
		typing = null;
		pointerX = -1;
		mc.options.guiScale().set(Math.max(1, mc.getWindow().getHeight() / 270));
		mc.resizeGui();
		mc.options.bobView().set(true);
		mc.options.fov().set(70);
		mc.options.toggleSprint().set(false);
		mc.options.toggleCrouch().set(false);
		if (mc.gui.hud.isHidden()) mc.gui.hud.toggle();
		mc.gui.hud.getChat().clearMessages(false);
		mc.gui.toastManager().clear();
	}

	void end(Minecraft mc) {
		if (mc.gui.screen() != null) mc.gui.setScreen(null);
		if (!mc.gui.hud.isHidden()) mc.gui.hud.toggle();
		mc.options.guiScale().set(0);
		mc.resizeGui();
	}

	/** Before each client tick: this tick's keys. Before filming the player hangs where it will start. */
	void keys(Minecraft mc, boolean running, int tick) {
		var me = mc.player;
		if (me == null) return;
		var here = ticks.get(Math.min(tick, ticks.size() - 1)).getAsJsonObject();
		var o = mc.options;
		String k = running ? here.get("k").getAsString() : "";
		hold(o.keyUp, k.indexOf('w') >= 0);
		hold(o.keyLeft, k.indexOf('a') >= 0);
		hold(o.keyDown, k.indexOf('s') >= 0);
		hold(o.keyRight, k.indexOf('d') >= 0);
		hold(o.keyJump, k.indexOf('j') >= 0);
		hold(o.keyShift, k.indexOf('c') >= 0);
		hold(o.keySprint, k.indexOf('r') >= 0);
		if (!running) {
			var p = here.getAsJsonArray("p");
			me.getInventory().setSelectedSlot(4);
			me.getAbilities().flying = true;
			var q = ticks.get(1).getAsJsonObject().getAsJsonArray("p"); // (already on its way: the first two ticks tell how fast)
			double vx = q.get(0).getAsDouble() - p.get(0).getAsDouble(), vz = q.get(2).getAsDouble() - p.get(2).getAsDouble();
			me.setPos(p.get(0).getAsDouble() - vx, p.get(1).getAsDouble(), p.get(2).getAsDouble() - vz);
			me.setDeltaMovement(vx * 0.91, 0, vz * 0.91);
			me.setOldPosAndRot();
		}
		look(mc, (tick + (running ? 1 : 0)) / 20.0);
	}

	/** After each client tick: how far the game's own moving came out from what was worked out, put right a little at a time. */
	void check(Minecraft mc, int tick) {
		if (tick < 1 || tick > ticks.size()) return;
		var me = mc.player;
		var p = ticks.get(tick - 1).getAsJsonObject().getAsJsonArray("p");
		double x = p.get(0).getAsDouble() - me.getX(), y = p.get(1).getAsDouble() - me.getY(), z = p.get(2).getAsDouble() - me.getZ();
		double d = Math.sqrt(x * x + y * y + z * z);
		off = Math.max(off, d);
		if (tick % 40 == 0) LOG.info("FW-CINE DEMO {} s: {} blocks off the plan ({} at most so far)", tick / 20.0, String.format("%.3f", d), String.format("%.3f", off));
		if (d > 0.005) me.setPos(me.getX() + x * 0.2, me.getY() + (me.onGround() ? 0 : y * 0.2), me.getZ() + z * 0.2);
	}

	/** Turns the player to where the mouse has it at a time: the mouse moves between ticks too. */
	void look(Minecraft mc, double t) {
		while (at > 0 && view[at][0] > t) at--;
		while (at < view.length - 2 && view[at + 1][0] < t) at++;
		double[] a = view[at], b = view[at + 1];
		double u = Math.clamp((t - a[0]) / (b[0] - a[0]), 0, 1), turn = net.minecraft.util.Mth.wrapDegrees(b[1] - a[1]);
		mc.player.setYRot((float) (a[1] + turn * u));
		mc.player.setXRot((float) (a[2] + (b[2] - a[2]) * u));
	}

	private static void hold(KeyMapping key, boolean on) {
		if (key.isDown() != on) key.setDown(on); // (whatever it is bound to)
	}

	/** On the server: a rocket that leaves the player's hand climbs straight up, and does not burst before the film cuts away. */
	static void rocket(FireworkRocketEntity r) {
		r.setDeltaMovement(0, 0.05, 0);
		try {
			Field life = FireworkRocketEntity.class.getDeclaredField("lifetime");
			life.setAccessible(true);
			life.setInt(r, 200);
		} catch (ReflectiveOperationException e) {
			throw new IllegalStateException(e);
		}
	}

	/** After each client tick: the buttons due by now. */
	void tick(Minecraft mc, double t) {
		if (typing != null && mc.gui.screen() instanceof ChatScreen chat) {
			String text = typing.o.get("text").getAsString();
			double until = typing.t + typing.o.get("until").getAsDouble(), enter = typing.t + typing.o.get("enter").getAsDouble();
			int due = (int) Math.round(text.length() * Math.clamp((t - typing.t) / (until - typing.t), 0, 1));
			EditBox box = (EditBox) read(ChatScreen.class, "input", chat);
			if (due > typed) {
				box.insertText(text.substring(typed, due));
				typed = due;
			}
			if (t >= enter) {
				typing = null;
				chat.handleChatInput(box.getValue(), true);
				mc.gui.setScreen(null);
			}
		}
		while (next < events.size() && events.get(next).t <= t) {
			Event e = events.get(next++);
			LOG.info("FW-CINE DEMO {} s: {} (screen {}, aiming at {})", String.format("%.2f", t), e.o, mc.gui.screen() == null ? "-" : mc.gui.screen().getClass().getSimpleName(),
					mc.hitResult == null ? "-" : mc.hitResult.getType() + " " + mc.hitResult.getLocation());
			switch (e.what) {
				case "hotbar" -> mc.player.getInventory().setSelectedSlot(e.o.get("n").getAsInt() - 1);
				case "attack" -> press(mc.options.keyAttack);
				case "use" -> press(mc.options.keyUse);
				case "close" -> {
					if (mc.gui.screen() instanceof AbstractContainerScreen<?> open) open.onClose();
					pointerX = -1;
				}
				case "command" -> {
					mc.gui.setScreen(new ChatScreen("/", false));
					typing = e;
					typed = 0;
				}
				case "click" -> {
					if (!(mc.gui.screen() instanceof AbstractContainerScreen<?> screen)) break;
					Slot slot = slot(screen, e);
					if (slot == null) {
						LOG.warn("FW-CINE WARN demo: nothing to click for {}", e.o);
						break;
					}
					boolean quick = e.o.has("quick");
					mc.gameMode.handleContainerInput(screen.getMenu().containerId, slot.index, e.o.has("button") ? e.o.get("button").getAsInt() : 0,
							quick ? ContainerInput.QUICK_MOVE : ContainerInput.PICKUP, mc.player);
					var w = mc.getWindow();
					pointerX = (double) read(MouseHandler.class, "xpos", mc.mouseHandler) * w.getGuiScaledWidth() / w.getScreenWidth();
					pointerY = (double) read(MouseHandler.class, "ypos", mc.mouseHandler) * w.getGuiScaledHeight() / w.getScreenHeight();
					pointerSince = t;
				}
				default -> LOG.warn("FW-CINE WARN demo: no such event {}", e.what);
			}
		}
	}

	/** Every frame: moves the pointer on its way to the next click. */
	void frame(Minecraft mc, double t) {
		if (!(mc.gui.screen() instanceof AbstractContainerScreen<?> screen)) return;
		if (pointerX < 0) {
			pointerX = screen.width / 2.0; // (where the game puts it when a screen opens)
			pointerY = screen.height / 2.0;
			pointerSince = t;
		}
		double x = pointerX, y = pointerY;
		for (int i = next; i < events.size() && !events.get(i).what.equals("close"); i++) {
			if (!events.get(i).what.equals("click")) continue;
			Slot slot = slot(screen, events.get(i));
			if (slot == null) break;
			double[] to = middle(screen, slot);
			double far = Math.hypot(to[0] - x, to[1] - y), when = events.get(i).t;
			double u = Math.clamp((t - pointerSince - 0.05) / Math.max(0.05, when - pointerSince - 0.13), 0, 1);
			u = Math.pow(u, 0.75); // (off quickly, then settling)
			u = u * u * u * (10 - 15 * u + 6 * u * u);
			double past = u * (1 + 0.05 * Math.sin(Math.PI * u) * 1.6), bow = Math.sin(Math.PI * u) * (i % 2 == 0 ? 0.06 : -0.09);
			// it does not land on the very middle
			double ox = (i * 7 % 5 - 2) * 0.9 * Math.min(1, far), oy = (i * 5 % 7 - 3) * 0.7 * Math.min(1, far), dx = to[0] + ox - x, dy = to[1] + oy - y;
			x += dx * past - dy * bow;
			y += dy * past + dx * bow;
			break;
		}
		var w = mc.getWindow();
		write(MouseHandler.class, "xpos", mc.mouseHandler, x * w.getScreenWidth() / w.getGuiScaledWidth());
		write(MouseHandler.class, "ypos", mc.mouseHandler, y * w.getScreenHeight() / w.getGuiScaledHeight());
	}

	/** The arrow itself, Windows' own as large as on a 1080p screen: the system draws it over the window, so it is in no saved frame. */
	static void pointer(GuiGraphicsExtractor g) {
		Minecraft mc = Minecraft.getInstance();
		var w = mc.getWindow();
		int tall = w.getHeight(), size = tall >= 1620 ? 64 : tall >= 810 ? 32 : 16;
		float real = 32F * tall / 1080, dot = 1F / w.getGuiScale();
		g.nextStratum();
		var pose = g.pose();
		pose.pushMatrix();
		pose.scale(dot, dot); // (in the picture's own dots)
		int x = (int) Math.round((double) read(MouseHandler.class, "xpos", mc.mouseHandler) * w.getWidth() / w.getScreenWidth());
		int y = (int) Math.round((double) read(MouseHandler.class, "ypos", mc.mouseHandler) * w.getHeight() / w.getScreenHeight());
		int r = Math.round(real);
		g.blit(Identifier.parse("fireworkwand_cine:textures/gui/cursor_" + size + ".png"), x, y, x + r, y + r, 0F, 1F, 0F, 1F);
		pose.popMatrix();
	}

	private static double[] middle(AbstractContainerScreen<?> screen, Slot slot) {
		return new double[]{(int) read(AbstractContainerScreen.class, "leftPos", screen) + slot.x + 7, (int) read(AbstractContainerScreen.class, "topPos", screen) + slot.y + 7};
	}

	private static Slot slot(AbstractContainerScreen<?> screen, Event e) {
		var slots = screen.getMenu().slots;
		if (e.o.has("slot")) return slots.get(e.o.get("slot").getAsInt());
		var item = BuiltInRegistries.ITEM.getValue(Identifier.parse(e.o.get("item").getAsString()));
		for (int i = 10; i < slots.size(); i++) if (slots.get(i).getItem().is(item)) return slots.get(i); // (past the crafting grid)
		return null;
	}

	private static void press(KeyMapping key) {
		KeyMapping.click(InputConstants.getKey(key.saveString()));
	}

	private static Object read(Class<?> c, String name, Object o) {
		try {
			Field f = c.getDeclaredField(name);
			f.setAccessible(true);
			return f.get(o);
		} catch (ReflectiveOperationException e) {
			throw new IllegalStateException(e);
		}
	}

	private static void write(Class<?> c, String name, Object o, double v) {
		try {
			Field f = c.getDeclaredField(name);
			f.setAccessible(true);
			f.setDouble(o, v);
		} catch (ReflectiveOperationException e) {
			throw new IllegalStateException(e);
		}
	}
}
