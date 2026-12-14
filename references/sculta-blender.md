# 用 Sculta 比较造型，在 Blender 里完成镜头

先想清楚看一张预览能决定什么。给副歌做一面透光的墙，比较开孔的疏密和轮廓，可以用 Sculta 一次试出多版。要看歌手走过时，哪一束光恰好在重拍扫过眼睛，就直接在 Blender 里试灯光、走位和机位。

## 先算一次修改的代价

拿最可能返工的一件试做，改一次关键参数，再看选中的版本怎样进入正片。和在同一个 Blender 工程里调整阵列、布尔修改器或用 `bpy` 批量出图比较。两边都可以一次启动处理整批。

- **能省下重复搭建和试渲时，用 Sculta。** 让同一份脚本生成多版，统一视角比较。只把入选的方案交给 Blender。
- **交接费工时，尽早停。** 若每版都要进 Blender 才看得出区别，或后面还要反复改孔距、倒角和拓扑，直接保留 Blender 的可调结构。已有的 Sculta 预览可作造型参考。

## 选择已有的调用方式

先检查项目依赖、可执行的 `sculta` 或 `sculta-3d`，以及当前会话已连接的 Sculta MCP 工具。只有 Node.js 或 `npx` 不代表已有 Sculta。没有可用入口时沿用 Blender，无需为试样改全局配置。

**把建模步骤保存在项目的 `.sculta` 文件中。** [Sculta-Pipe](https://github.com/wrong-nebula/sculta/blob/main/docs/reference/language-and-formats.md) 是几种入口共用的建模语言。保留入选参数、版本和生成方式，确保新会话能独立复现。

| 任务 | 建议入口 | 做法 |
| --- | --- | --- |
| 偶尔试几版，有终端 | [CLI](https://github.com/wrong-nebula/sculta/blob/main/docs/reference/cli.md) | 默认选择。直接运行脚本，检查退出状态和预览。项目已装 `sculta-3d` 时可用 `pnpm exec sculta`。 |
| 边看边改，已有 [MCP](https://github.com/wrong-nebula/sculta/blob/main/docs/how-to/connect-ai-agents.md) 会话 | MCP | 用 `eval` 试形，`inspect` 查分件。尝试分支前用 `tx` 保存检查点，回退后重新导出。用 `export` 并设 `scene: true`，把选中的改动写回脚本。 |
| 批量组合参数，已有 JS/TS 环境和依赖 | [sculta-3d API](https://github.com/wrong-nebula/sculta/blob/main/docs/how-to/embed-wasm-js.md) | 一次 `loadSculta()`，各版独立 `createSession()`。检查 `eval` 结果，用 `exportScenePngBytes` 出图，入选后用 `exportSceneBytes("glb")` 取网格。在 `finally` 里调用 `session.free()`。 |

## 从开孔墙试起

以下示例用 Sculta 0.4.6 验证。把脚本存为 `panel.sculta`，改 `n` 比较三、五、七个圆孔。需要独立调整的部件各自命名，临时切割体用 `_` 开头。

```text
units("m")
n = 7
pitch = 0.75
_holes = cyl(0.25, 0.5, axis=y, at=(-(n-1)*pitch/2, 0, 1.5)) | array(n, (pitch,0,0))
panel = box(6, 0.2, 3, z0=0) | cut(_holes)
```

```sh
sculta eval --strict --scene --view quad --render panel-7.png panel.sculta
```

每版用独立文件名。查看预览和几何检查结果，确认没有漏件。多部件预览和导出都带 `--scene`，否则默认只取最后修改的部件。选定后运行 `sculta eval --strict --scene --out panel.glb panel.sculta`。

## 交给 Blender 时检查什么

优先把 GLB 导入独立集合，保留镜头工程里的灯光、相机和动画。核对分件、尺寸、朝向和材质。npm 版的 [`.blend` 导出](https://github.com/wrong-nebula/sculta/blob/main/bin/blend-bridge.mjs)也会调用本地 Blender 导入 GLB 再另存，无法恢复建模步骤或修改器。

- **静态布景。** 用正式机位试渲，检查轮廓、接缝、法线和贴图。仅用于远景且画面合格时，可直接用导入的网格。要继续倒角、细分或变形时，先检查三角面和连通性。`--strict` 检查的是导出前的几何。[glTF 会拆分部分顶点](https://docs.blender.org/manual/en/5.2/addons/scene_gltf2.html)，导入时勾选合并顶点也未必能接回。修补成本高时，在 Blender 按选定尺寸重建。
- **会动的部件。** 先试转一次，看支点是否留在原地。重复件可把支点放在原型局部原点，再用 `inst` 摆放。例如下列两根柱子可绕各自的柱底转动。它们可能共享网格，独立移动或旋转无需拆开，单独改形前检查是否要复制网格数据。

```text
_post = cyl(0.16, 2.4, z0=0)
inst(_post, at=[(-1.2, 0.8, 0.2), (1.2, 0.8, 0.2)], name="post")
```

造型确定后，在 Blender 中完成材质、灯光、动画和最终渲染。若要重新生成几何，先导入新集合对照，保留已经调好的镜头和绑定。
