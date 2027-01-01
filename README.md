# RoboMaster 2027 armor panel CAD

SolidWorks and STEP models of the 2027 LED armor panel and its mount, plus a page for making your own light patterns.

![Panel on its mount in SolidWorks](images/solidworks.png)

## Get started

Click **Code > Download ZIP**, unzip it, and open `cad/armor_with_mount.SLDASM`.

| You want | Open |
|---|---|
| A panel | `cad/panels/armor_red_3` and so on: red or blue, with 1, 3, 4, 7, base or outpost |
| An unlit panel | `cad/panels/armor_off` |
| The mount, with cables and plugs | `cad/mount/armor_mount` |
| The mount without cables | `cad/mount/armor_mount_no_cable` |
| Panel and mount together | `cad/armor_with_mount.SLDASM` |
| Your own pattern | `pattern-maker/index.html` |
| Realistic glowing renders | `render/armor_panel_2027.blend` (Blender 5.0) |

Every part comes as `.SLDPRT` and `.step`. The SolidWorks files need **SolidWorks 2026 or newer**. In older versions, or any other CAD program, use the `.step` files.

## Put a panel on your robot

1. Insert the mount and mate its flat back or its flat bottom to your chassis. Both have M4 holes (see the table below).
2. Insert a panel and mate its origin and planes to the mount's. All the parts share the same origin, so the panel lands in the right place, tilted 15°.

To change the pattern later, right-click the panel, choose **Replace Components**, and pick another panel file.

## Make your own pattern

1. Double-click `pattern-maker/index.html`. It opens in your browser and works offline.
2. Pick a starting pattern, then click or drag over the LEDs.
3. Click **Download STEP** and open the file in SolidWorks.

![Pattern maker](images/pattern_maker.png)

You can also do it inside SolidWorks: every LED is its own face, so select the faces and change their color.

## Render it

The CAD files have plain colored dots. For the real glow, use the Blender file. Allow scripts when it asks, and click the round icon furthest right at the top of the 3D view to see the lights. Then open the sidebar (N) and the **Armor** tab to choose the color, pattern and brightness, or click single LEDs on and off.

![Blender renders of 3, base and outpost](images/render.png)

## Key dimensions (mm)

| | |
|---|---|
| Panel | 141 x 125 x 22 |
| Tilt on the robot | 15° (75° between the hit face and the ground) |
| Mount side frames | 15 wide, 86 between centers |
| Rear M4 holes | 18 and 48 above the bottom face |
| Bottom M4 holes | 9 and 27 from the rear face, the second 10 deep |
| Panel lock screws | M4 x 10, one on top of each side frame |
| Cable | 4.5 diameter, plug tip about 170 behind the panel |

In every file, x points right seen from the front, y points up the panel and z points out of the hit face. z = 0 is the back of the panel. `cad/led_positions.csv` lists all 288 LEDs and which patterns use them.

## How accurate it is

This is an unofficial model, rebuilt from the drawings and photos in the RoboMaster 2027 building specification V1.1.0. It isn't RoboMaster's own CAD.

- **From dimensions in the drawings:** everything in the table above except the cable.
- **Measured off the drawings, about ±0.3:** all other outside shapes, the contact block, the cable and the plug. Check against a real part before you machine anything that has to fit tightly.
- **Fitted to photos:** the 6.43 LED spacing and the groove behind the front plate.
- **Estimated:** the pins inside the plug. The threads are plain rings, and the LED circuit board isn't modeled.
- The M8 thread size is read from the drawing, not stated in the spec.
- The colored dots sit on the surface of the front plate. On the real panel the LEDs are behind it.

The rules don't allow changing the armor panel or its mount.

## Change the geometry

`pip install cadquery`, edit `source/armor_geometry.py`, then run `python source/build_cad.py`. This rewrites the STEP files and the pattern maker's data. The SolidWorks files are made by opening the STEP files and saving them.

## License

[MIT](LICENSE): anyone can use, change and share these files, including in commercial work. Just keep the license text with any copies.

It covers the files in this repo. The armor panel design and the RoboMaster name belong to RoboMaster, which has not reviewed or endorsed this model.
