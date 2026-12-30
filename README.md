<p align="center"><img src="release/logo.png" alt="Logo" width="200"></p>
<h1 align="center">
	Build Your Own Fireworks
</h1>

This mod lets you turn anything you build in Minecraft into a firework.

**Version:** Fabric 26.4 and 26.4.1 (requires Fabric API)

![Thumbnail](release/images/thumbnail.png)

## Key Features

*   Select any build, and turn it into a firework.
*   The firework explodes in the shape and colors of your build.
*   Works on builds of up to 256 blocks on each side.
*   Everyone sees the front of the shape, no matter where they are standing.
*   Visible from up to 512 blocks away.
*   Add fade colors, trails, and twinkle, or mix it with regular firework stars.
*   Can be used in survival, no cheats needed.
*   Works in multiplayer.

## Limitations

*   A firework star can hold up to 32,768 blocks. By default, only the blocks you can see from the outside count.
*   Small builds look sparse when they are scaled up. The more blocks your build has, the more detailed the firework will be.
*   Black blocks show up as dark gray, since black can't be seen in the night sky.

## Making a Firework

First, craft a Firework Wand using 2 sticks, 2 gold ingots, and a firework rocket. You can also find it in the "Tools & Utilities" tab in creative.

1.  While holding the wand, left click a block to set the first corner, and right click a block to set the second corner. A box will appear around your selection.
2.  Stand in front of your build, and run the command `/fireworkstar`. You will get a firework star with your build stored in it. The side you are facing will be the front of the firework.
3.  Craft the star with paper and gunpowder to get your rockets, like any other firework.

Now launch it! They look best at night.

## Effects

*   **Fade colors:** Craft the star with any dyes.
*   **Trail:** Craft the star with a diamond.
*   **Twinkle:** Craft the star with glowstone dust.

The trail and twinkle recipes also work on regular firework stars.

## Commands

*   `/fireworkstar [<scale>] [surface|all]` - Turns your selection into a firework star. If a scale is specified, scales the firework by the given number, where 1 is the same size as your build. If not, it will be about the size of a large regular firework. Use "all" to include the blocks hidden inside of your build.
*   `/fireworkwand sparksize vanilla|scaled` - Use "scaled" to make the sparks larger on larger fireworks, so that they look solid.
*   `/fireworkwand colors block|vivid` - Use "vivid" to make the colors brighter.
*   `/fireworkwand sparks normal|festival` - A firework shows up to about 9,000 sparks. Use "festival" to show every block of your build. This needs a good computer.
*   `/fireworkwand style show|classic` - Use "classic" to make the sparks move and fade like regular fireworks.

The `/fireworkwand` settings only change what you see, and are saved for the next time you play.

## Multiplayer

The mod has to be installed on the server, and by every player who wants to see the fireworks.

## About the Screenshots

The city is a map of Tokyo, made with data from Project PLATEAU (MLIT Japan), © OpenStreetMap contributors, and the Geospatial Information Authority of Japan. The shaders are a modified version of Photon by SixthSurge.
