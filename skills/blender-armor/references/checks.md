# Blender 脚本用法与验收

脚本随技能目录分发。使用 Blender 自带的 Python、bpy、mathutils 和 NumPy。已在 Blender 5.3.1 测试。先确认本机可执行文件与技能根目录。以下 PowerShell 例子在项目根目录运行，文件、场景和对象名换成当前工程的实际名称。临时脚本和报告放项目工作目录。先从小样验证，`--python-exit-code 1` 可使未捕获的脚本异常返回失败。

```powershell
$blender = 'D:\Blender\blender.exe'
$codexDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$scripts = Join-Path $codexDir 'skills\blender-armor\scripts'
$check = Join-Path $scripts 'inspect_scene.py'
$project = 'work\model.blend'
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 $project -P $check
```

新建工程时用 `-b --factory-startup` 调用项目自己的构建脚本。已有工程把文件名放在 `-P` 之前，将改动另存。运行 [甲片小样](modeling.md) 或下面的关节检查时，把代码存到工作目录，按下例把脚本目录作为最后一个参数传入。

```powershell
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P work\build.py -- $scripts
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 $project -P work\joint.py -- $scripts
```

## 关节与接地

在 `joint.py` 中列出真实枢轴、活动件与固定件。坐标轴选枢轴的局部轴，根据屈伸方向给带符号的角度。确认枢轴轴向正确且终点确实达到目标姿态。例中角度与采样数只演示接口。

```python
import sys, json, bpy
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(sys.argv[-1]).resolve()))
from sweep import sweep
obj = bpy.context.scene.objects
r = sweep(obj["右肘枢轴"], [obj["前臂外壳"], obj["前臂镶边"]],
          [obj["上臂下片"], obj["上臂次片"]], 56, axis="Z", steps=31)
print(json.dumps(r, ensure_ascii=False))
```

- 扫描在内存中取当前可见的求值网格和有截面的曲线，绕枢轴对活动件刚性旋转。不会递归加入子物体，明确纳入根座、包边和其他突出物。固定在同一个甲片上的附件随宿主整体转，不将它们之间设计好的接触计为故障。
- `hits` 逐条给出角度、活动件、固定件和相交三角面配对数。先粗扫含起止的角度，命中处复现侧面并核对贴合意图。若需让位，沿扫过的区域修开口、重建包边和内衬，再把相邻第二片也纳入复测。新增细节或修改器后重新测。原案例两侧各查了 121 个姿势，实际采样密度取决于转角、臂长和最小细节。
- 这是离散表面检查，可能漏掉两个角度之间的穿插、完全包含或柔性变形，擦边也可能命中。仅在 `hits` 为空时报告“所测对象在这些角度未发现表面相交”。要判断间隙，另做双向表面距离采样，注明估计精度。绑定、布料或受约束联动需逐姿态重新求值。
- 平台有台阶或浮雕时，从脚跟、前掌和下摆的采样点上方朝下对实际地面做射线检测。使用点与首个有效地面交点的高度差，配合 BVH 判断穿面。单纯比较包围盒最低点与 Z=0 会漏掉斜坡、碎石和高差。分别记录预期受力区域、足弓和离地布边。

## 画幅与依赖

```powershell
& $blender -b --factory-startup --disable-autoexec --python-exit-code 1 $project -S '全身' -P $check -- --collection '主角' --object '头冠' --margin 0.01 --report 'work\full.json'
```

- 不给目标时列出活动场景、相机、分辨率、渲染边界、顶层集合、图片打包状态与链接库。用 `-S` 切换场景。`--object` 和 `--collection` 可重复，名称须完全匹配。集合含子集合。`--report` 仅创建新文件，重复运行改名或省略它。
- 目标报告含世界坐标最小和最大值、顶点数、深度裁切数及 `margins_LRBT`，依次是左、右、下、上相对于整幅宽高的留白比例。负值表示出框。`--margin` 可选，示例要求目标距每边至少 1%。不达标或超出相机近远裁剪面时脚本抛错。胸像或局部特写只测应完整入镜的部件。
- 结果按活动视图层中可见且未禁用渲染的直接网格、传统曲线、曲面和字体求值。支持普通透视与正交相机。若有仅在视口隐藏的目标几何或检测到实例生成器，会列入 `hidden_in_viewport` 或 `instancers`，指定边距时拒绝判为通过。在临时副本中显示这些目标或将实例转为实体再测。脚本不会展开实例，也不模拟最终渲染细分、着色器置换、遮挡、合成裁切或景深。遇到视图与渲染有差别时，以实际成图复核。图片和链接库清单只做提示，序列、缓存、字体等仍需另查。

## 最后一次重开

1. 恢复展示姿态、活动相机、渲染区域、材质覆盖和需要的集合。多场景核对合成节点引用、分辨率、样本和相对输出路径。角色跨场景共享时检查改动是否波及其他成图。
2. 保存工程。自包含交付时打包可打包的资源，必要外部文件用相对路径随包提供。将交付副本放入空目录，检查有无指回工作目录的绝对路径，再用新进程重开。使用工程的渲染器低采样试渲，设备不可用时再选可用后端。临时分辨率和采样不要写回。
3. 重新读图核对尺寸、内容、机位、裁切和细节。需要打包时回读 ZIP 条目，核对源文件清单、大小与哈希。实际验证了哪些机位就说明哪些，未做全片检查时避免概括为全部通过。
