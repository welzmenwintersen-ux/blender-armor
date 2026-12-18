[← Blender Armor](../README.md)　 /　 建模图例

# 索伦与安格玛巫王

<p align="center">
  <a href="sauron.md"><img src="images/sauron/black-tower.webp" width="54%" alt="索伦举戒踏上王阶，战锤横过腰际，披风在另一侧散开"></a>
  <a href="witch-king.md"><img src="images/witch-king/long-night.webp" width="43%" alt="巫王执剑站在拱门下，锁链落到右靴旁的锤头"></a>
</p>

**[索伦 · 举戒与握锤](sauron.md)**　·　**[巫王 · 着袍与卸袍](witch-king.md)**

遮住两人的头盔，只看手和脚，哪一柄锤还悬着？索伦的左手托住长柄，锤头悬在身前。巫王的锤尖已经抵住石板，最后几枚链环在靴边由竖转横，扣进锤颈。

点全身图进入各自的制作过程，或往下看两副肩甲的区别。

## 肩甲怎样改变轮廓

**索伦的肩刺向上挑。** 沿着尖刺往下看，刺根连在拱起的肩壳上。再往下，几片弧形护甲搭在上臂外侧。把纹理关掉，肩冠和每片甲的边线仍然清楚。

<p align="center">
  <a href="images/sauron/pauldron-clay.webp"><img src="images/sauron/pauldron-clay.webp" width="49%" alt="索伦肩甲白模，尖刺扎根于肩冠，向下接入弧形层片"></a>
  <a href="images/sauron/pauldron.webp"><img src="images/sauron/pauldron.webp" width="49%" alt="索伦肩冠的高刺和向下层叠的弧形甲片，边缘露出亮色"></a>
</p>

**巫王的刃口向下叠。** 从圆弧形的肩顶往袖口看，每排尖角下都留着暗缝，刚好能看出哪片压在上面。放大看最靠近黑布的下缘，能分清钢片和衣褶。

<p align="center">
  <a href="images/witch-king/pauldron-clay.webp"><img src="images/witch-king/pauldron-clay.webp" width="49%" alt="巫王肩甲白模，弧线下缘被分成一排向下的尖角"></a>
  <a href="images/witch-king/pauldron.webp"><img src="images/witch-king/pauldron.webp" width="49%" alt="巫王肩甲向下展开，数道波形刃口与下方的阴影交替"></a>
</p>

*左图为同机位白模，右图为最终材质。点击局部图可看大图。白模保留场景灯光，因此仍带有环境色。*

## 在自己的工程里试一次

先[下载仓库 ZIP](https://github.com/welzmenwintersen-ux/blender-armor/archive/refs/heads/main.zip) 并解压，在仓库根目录执行这两条命令。只要 `blender` 在 PATH 中，就能从空场景开始练习。

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P examples/rib_plates.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 build/rib_plates.blend -P examples/clay.py -- --out build/clay.png
```

[第一条命令](rib_plates.py)搭出三片肋甲，保存工程和材质图。[第二条命令](clay.py)在场景副本里换上同一种灰色材质，输出白模。在白模中，展开那组甲片的 UV 格线消失了，装配那组的包边和铆钉还在。

<p align="center">
  <a href="rib_plates.jpg"><img src="rib_plates.jpg" width="49%" alt="蓝黑钢肋甲与展开的 UV 格线"></a>
  <a href="images/rib-clay.webp"><img src="images/rib-clay.webp" width="49%" alt="同一机位的肋甲白模，网格消失，嵌线、包边和铆钉仍可辨认"></a>
</p>

<details>
<summary><strong>用自己的 .blend 检查肩甲、手指或膝盖</strong></summary>

先在工程里选好相机和灯光。把下面的 `hero.blend` 换成工程路径，输出文件需使用新名字。

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 hero.blend -P examples/clay.py -- --out build/hero-clay.png
```

- 默认沿用当前场景、机位、画幅和照明。可在 `--` 之后追加 `--scene "场景名" --camera "相机名"`，名称要与工程一致。
- 小样可用 `--size 1200 800 --samples 16`。请保持原机位的宽高比。画面太亮时可加 `--ev -1`。
- 脚本使用 Cycles，跳过合成与序列编辑器，不会保存源工程或覆盖已有 PNG。透明、发光和材质置换也会受到替换的影响。检查甲片时，宜先在工作副本里隐藏挡住人物的雾盒或特效平面。
- 白模适合观察转折和搭接。看不到缝隙时，还可以换到侧面或做[关节检查](../skills/blender-armor/references/checks.md)。

</details>

---

图例取自两套 Blender 人物工程的 Cycles 渲染，供非官方角色建模学习使用。仓库提供图例与练习脚本，角色工程和影视素材未收录。

[索伦](sauron.md)　 ·　 [安格玛巫王](witch-king.md)　 ·　 [安装技能](../README.md#安装)
