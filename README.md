# 江姐在川大

四川大学江姐纪念馆的三维重建与数字档案。沿庭院走进江姐纪念展厅、川大英烈事迹展厅与女生寝室，也可以检索展文，直接跳到展板前。

[Blender 工程](https://github.com/hwzhangcs/jiangjie-memorial/releases/download/v1.0.0/jiangjie.blend) · [深化 GLB](https://github.com/hwzhangcs/jiangjie-memorial/releases/download/v1.0.0/jiangjie.glb) · [完整静态网页](https://github.com/hwzhangcs/jiangjie-memorial/releases/download/v1.0.0/site.zip) · [五段馆内影像](https://github.com/hwzhangcs/jiangjie-memorial/releases/tag/media-v1)

![从纪念馆庭院看江姐立像与展厅](public/images/3.webp)

## 查看和编辑

- **编辑模型**　用 Blender 4.5 打开 `jiangjie.blend`。14 组场景可以独立显隐，含 46 个相机、108 盏灯、157 块独立展板和 102 个已打包图像资源。默认相机为 03 院中立像。
- **导入其他软件**　使用 `jiangjie.glb`。深化模型有 2,161,301 个三角面。网页将同一模型按区域拆成十组，按需加载，共享压缩纹理。
- **浏览网页**　解压 `site.zip`，在含有 `index.html` 的目录运行 `python3 -m http.server 8000 --bind 127.0.0.1`，打开 <http://127.0.0.1:8000/>。漫步时用 WASD 或方向键行走，拖动转向。手机支持摇杆操作。
- **观看影像**　在页面底部展开「馆内影像」，下载原片并选择本地文件播放。视频独立分发。

## 从源码运行

需要 Node.js 22 或更高版本。仓库已包含完整网页需要的模型分块、导览图和展文，运行网站无需安装 Blender。

```sh
npm ci
npm start
```

打开 <http://127.0.0.1:4173/>。`npm run build` 生成可独立部署的 `dist/`。

| 目录 | 内容 |
| --- | --- |
| [建模](建模/) | [场景组合](建模/build.py)、[网格与 GLB 导出](建模/meshlib.py)、[建筑](建模/halls.py)、[雕像](建模/statue.py)、[室内](建模/interior.py)、[灯光与相机](建模/render.py) |
| [工具](工具/) | 模型转换、展板整理与阅读机位计算 |
| [site](site/) | 网页、档案检索、Three.js 分区加载、自由漫步与构建脚本 |
| [data](data/) | 46 个视角、171 条展文、漫游范围、模型清单与 Blender 检查结果 |
| [public](public/) | 网页需要的 GLB 分块、贴图、展板和预览图 |

### 重新打包模型

将下载的深化 GLB 放在 `release/jiangjie.glb`，运行 `npm run models`，再运行 `npm run build`。分区依赖原有场景层级与组名。建模单位为米，Z 轴向上，导出 glTF 时转为 Y 轴向上。

[Python 建模脚本](建模/build.py)保留了原始制作流程，依赖见 [requirements.txt](requirements.txt)。从头构建还需本地 OBJ、制作材质、中文字体和原始展陈字版，这些中间素材未随仓库分发。修改现有模型可直接使用已打包的 Blender 工程。

## 许可

项目代码按 [MIT](LICENSE) 发布。模型、网页展陈资料和视频另见[来源与权利说明](MEDIA.md)。本项目为学生实践作品，空间尺寸为估算。
