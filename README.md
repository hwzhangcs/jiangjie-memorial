# Jiangjie Memorial at Sichuan University

Explore the courtyard, exhibition halls and former student dormitory associated with Jiang Zhujun (Jiangjie). The Chinese-language archive connects 12 stories with a student timeline, 171 searchable exhibit records and 46 viewpoints. Select a record to move directly to its location in the 3D reconstruction.

[Blender project](https://github.com/hwzhangcs/jiangjie-memorial/releases/download/v1.0.0/jiangjie.blend) · [Full GLB](https://github.com/hwzhangcs/jiangjie-memorial/releases/download/v1.0.0/jiangjie.glb) · [Static website](https://github.com/hwzhangcs/jiangjie-memorial/releases/download/v1.0.0/site.zip) · [Five museum films](https://github.com/hwzhangcs/jiangjie-memorial/releases/tag/media-v1)

![The courtyard statue and exhibition hall](public/images/3.webp)

## Run the website

Use Node.js 22 or later. The repository includes the model sections, images and exhibit data. No Blender installation is required to run the tour.

```sh
npm ci
npm start
```

Open <http://127.0.0.1:4173/>. Select **自由漫步** to walk with WASD or the arrow keys. Drag to turn, or use the on-screen joystick on mobile. Open **馆内影像** near the bottom of the page to download a film and play it from a local file.

Run `npm run build` to produce a deployable `dist/` folder. To view the prebuilt website, extract `site.zip`, run the following command beside `index.html`, then open <http://127.0.0.1:8000/>.

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

## Edit the reconstruction

Open `jiangjie.blend` in Blender 4.5 to edit 14 scene collections. The file contains 46 cameras, 108 lights, 157 individual exhibit panels and 102 packed images. Camera 03 looks toward the statue. Camera 01 gives an overview, and camera 21 is intended for a cutaway.

For other 3D tools, use `jiangjie.glb`. The web build splits its 2,161,301 triangles into ten sections and shares compressed textures across them. To regenerate those sections, place the downloaded file at `release/jiangjie.glb` and run the following commands. Keep the original numbered group hierarchy when editing.

```sh
npm run models
npm run build
```

## Source guide

| Directory | Purpose |
| --- | --- |
| [modeling](modeling/) | [Scene assembly](modeling/build.py), [mesh export](modeling/meshlib.py), [architecture](modeling/halls.py), [sculpture](modeling/statue.py), [interiors](modeling/interior.py) and [Blender rendering](modeling/render.py) |
| [tools](tools/) | Source conversion, panel extraction and camera placement |
| [site](site/) | Archive interface, search, Three.js rendering, movement controls and build scripts |
| [data](data/) | Camera positions, exhibit records, walkable areas and model validation reports |
| [public](public/) | Web-ready model sections, textures, panel images and previews |

The Python scripts work in metres with Z up and export glTF with Y up. Rebuilding from raw inputs requires [Python dependencies](requirements.txt), source OBJ files in `source-models/OBJ/`, textures in `modeling/textures/`, panel data in `exhibits/` and suitable Chinese fonts. These production inputs are separate from the public repository. With those inputs available, `python modeling/build.py` generates `models/jiangjie.glb`. The Blender scripts also require Blender's Python environment.

The current Python source includes additional side-door hardware. Building from the production inputs yields 2,166,365 triangles. To package this variant without replacing the original release file, run `npm run models -- models/jiangjie.glb` followed by `npm run build`. Both commands update local website assets. Run `npm run models` with the original release GLB and rebuild to restore the published layout.

Chinese text is preserved for the visitor interface, historical records and scene labels used to locate exhibits.

## Rights and scope

The [MIT license](LICENSE) covers the code. See [media and model rights](MEDIA.md) for the exhibits, films, textures and 3D files. This student reconstruction uses estimated dimensions and is unsuitable for surveying or construction.
