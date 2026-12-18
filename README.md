# Blender Armor · 中世纪暗黑风格全甲人物建模

<p align="center">
  <a href="examples/sauron.md"><img src="examples/images/sauron/one-ring.webp" width="50%" alt="索伦举起戴戒的右手，铁冠、肩刺和指爪在暮色中分开"></a>
  <a href="examples/witch-king.md"><img src="examples/images/witch-king/burning-sword.webp" width="47%" alt="安格玛巫王的火剑照亮盔眉、颊甲和肩甲叠刃"></a>
</p>

**[索伦](examples/sauron.md)**　·　**[安格玛巫王](examples/witch-king.md)**　·　**[全部图例](examples/README.md)**

索伦举起魔戒，天光从张开的指缝里透过。安格玛巫王迈出一步，袍摆露出护膝，垂链在靴边打弯。点开两幅图，放大对照同一机位下的白模与成片。

`$blender-armor` 是一个给 Codex 用的 Blender 建模技能。可以从参考图制作分片铠甲、兵器和罩袍，也可以接手已有的 `.blend`，按截图精修局部，用同机位渲染核对改动。

## 安装

需要能运行本地命令的 Codex 和 Blender。示例在 Windows、Blender 5.3.1 和 Cycles 下验证，使用 Blender 自带的 Python 环境。

将下面这句话发给 Codex 即可安装技能。

```text
请用 $skill-installer 从 https://github.com/welzmenwintersen-ux/blender-armor/tree/main/skills/blender-armor 安装 blender-armor。
```

也可以[下载仓库 ZIP](https://github.com/welzmenwintersen-ux/blender-armor/archive/refs/heads/main.zip)，解压后将 [skills/blender-armor](skills/blender-armor) 整个文件夹复制到 `$CODEX_HOME/skills/`。未设置 `CODEX_HOME` 时，目标文件应位于 `~/.codex/skills/blender-armor/SKILL.md`。已有同名技能时，先核对版本并保留自己的改动。

## 第一次使用

在 Codex 的新对话里输入 `$blender-armor`，附上参考图或工程路径。下面四条可以分别使用。

**新建角色**

> 用 $blender-armor 制作一名原创的全甲守卫，站在雨后的石廊里。先用中性棚光检查正面、侧面和跨步姿势，再做分片腹甲、旧钢表面的磨损和披风湿边。交付可编辑的 .blend、全身主图和手部近景。

**精修局部**

> 用 $blender-armor 修改我上传的工程。截图里手腕转折太硬，请保留掌心方向、手指高度和镜头，修正腕口到掌背的过渡。另存一版，用原机位给出修改前后对照，再补一张侧视图。

**检查关节**

> 用 $blender-armor 检查右肘从当前姿势到伸直时，前臂外壳和包边会不会碰到上臂叠甲。列出检查对象、角度范围和采样数。若有相交，给出对应角度和零件名称，检查完保持原姿态。

**调整步态并检查着袍与卸袍的区别**

> 用 $blender-armor 稍微加长这个迈步人物的腿。保留两脚的落点、鞋底厚度和握剑姿势，先用同一组正交机位看改前改后，再从灰黑棚光下拍一组着袍和卸袍持械的全身对照。检查链锤落地、吊环和甲片的接合。

## 建模时怎样判断问题出在哪里

| 看到的现象 | 先检查 | 再决定如何修改 |
| --- | --- | --- |
| 腿显得短 | 在相同机位标出髋、膝和踝，补一张正交侧视 | 区分骨段长度、衣摆遮挡和透视缩短。需改骨段时固定踝点，分别求前后膝位置 |
| 握拳时手甲糊成一整块 | 临时隐藏指根覆片，查看指节分缝和内衬 | 调整交叠、内折边和暗缝，再恢复覆片 |
| 黑钢在火光下变成亮银 | 保持曝光不变，对比棚光与场景光 | 分开调整反射宽度、边缘磨损与积灰 |
| 指尖和冠尖看起来相碰 | 比较三维间隙和画面中的轮廓 | 确认是投影重叠后，优先调整允许移动的相机 |
| 侧面从眼缝下方看到背景 | 对照相邻像素的射线命中，检查眉弓、内兜和颊甲之间的缺口 | 让消光内衬从颊甲内侧回折，再查两侧与背面 |
| 链条悬空或脱节 | 按顺序检查两端吊环和每一节闭合中心线 | 先校正穿套，再检查真实管径、倒刺和落地支点 |

详细说明见 [技能入口](skills/blender-armor/SKILL.md)、[固定踝点与链环检查](skills/blender-armor/references/fit.md)、[甲片与布料](skills/blender-armor/references/modeling.md)、[材质与镜头](skills/blender-armor/references/lookdev.md) 和 [脚本用法与验收](skills/blender-armor/references/checks.md)。

## 在本地搭出三片肋甲

![左侧为拉开间距的三片肋甲和 UV 格线，右侧为搭接后的蓝黑钢、黄铜线和铆钉](examples/rib_plates.jpg)

[生成肋甲](examples/rib_plates.py) · [用白模检查包边与搭接](examples/README.md#在自己的工程里试一次)

下载完整仓库后，在仓库根目录依次运行下面两条命令。`blender` 需在 PATH 中。若使用 PowerShell，也可以把开头的 `blender` 换成 `& 'D:\Blender\blender.exe'`，路径按实际安装位置填写。

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P examples/rib_plates.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 build/rib_plates.blend -P skills/blender-armor/scripts/inspect_scene.py -- --collection Separated --collection Assembled --margin 0.04 --report build/frame.json
```

第一条命令从空场景生成 `build/rib_plates.blend` 和 `build/rib_plates.jpg`，并检查装配状态下相邻甲片表面是否相交。第二条重开工程，要求两组模型与画面四边至少相距 4%，将结果写入 `build/frame.json`。示例不会覆盖已有的同名文件。再次运行时，可在第一条末尾加 `-- --out build-2`，并相应替换第二条中的输入和报告目录。

## 脚本与适用范围

| 脚本 | 用途 | 使用时要留意 |
| --- | --- | --- |
| [plate.py](skills/blender-armor/scripts/plate.py) | 由成对边线生成带 UV、厚度和倒角的甲片，并沿曲面放置包边 | 手工改动甲面后，曲线可能需要重新投射 |
| [stance.py](skills/blender-armor/scripts/stance.py) | 固定踝点，按新骨段长、骨盆位移和屈膝方向求膝点 | 返回坐标与检查量。原腿接近笔直时给出膝向参考点 |
| [chain.py](skills/blender-armor/scripts/chain.py) | 按闭合中心线检查普通链环的穿套顺序和圆截面余量 | 实体外壳、端件和倒刺仍需单独检测 |
| [sweep.py](skills/blender-armor/scripts/sweep.py) | 在指定角度范围内检查两组刚性零件的三角面相交 | 离散采样可能漏掉采样点之间的接触或完全包裹 |
| [inspect_scene.py](skills/blender-armor/scripts/inspect_scene.py) | 读取相机、图像依赖和几何范围，计算画面留白 | 画框以内的零件仍可能被遮住，需要查看渲染结果 |

站姿与链环计算脚本都只读。可直接运行[站姿与链环示例](skills/blender-armor/references/fit.md)来检查输入、单位和输出。

技能面向静态造型与局部活动检查。仓库提供工作流程、脚本、肋甲练习和角色建模图例。索伦与安格玛巫王为非官方角色习作，图例取自 Blender 实渲。完整人物工程、电影素材和动画绑定未随仓库提供。
