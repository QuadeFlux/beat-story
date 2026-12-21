# 单片扩展速查

只改该集 film.json 同级的 custom.py。新工程加 `--extras` 可直接使用[完整示例](../examples/custom.py)，含 reading 场景、桌面遮挡、隔板、风扇、按 hits 落下的书页和 rays。配套镜头用 `bs.py ref quick`。改 Python 会使本集镜头缓存失效。只执行可信的工程代码。

## 接口

`from kit import SetDef, PropDef, shape_geo`。把名字注册到模块级字典 SETS、PROPS、FX，JSON 以 set 或 type 引用。spec 是当前镜头、道具或效果的字典。

- `SetDef(name, variants, anchors, keys=(), bg=None, back=None, occlude=None, glow=None, cam=(960,540,1.), window=None, floor=1000)`。variants 是列表，anchors 如 {"seat":(560,465)}。静态 bg(variant,spec) 返回 1920×1080 Pillow RGB 图，动态 back / occlude / glow 均为 (ctx,spec,variant)，直接画到 ctx.p。
- `PropDef(geo, draw, layer='front', glow=None, keys=())`。geo(ctx,spec) 返回字典，shape_geo 给 x、y、default=(x,y)，可增命名点供 id.点名 引用。draw 和 glow 均为 (ctx,spec,g)，g 是 geo 结果。keys 声明允许的额外字段。用 `keys={'*'}` 放宽未知字段和场景 variant 检查，仍需合法图层及坐标。
- 简写 `SETS={'room': room}`、`PROPS={'fan': fan}`、`FX={'rays': rays}` 的函数签名都是 (ctx,f,spec)。简写场景仅画 back，锚点用 `ANCHORS={'room':{'seat':(560,465)}}`。要遮挡选 SetDef。简写道具默认 front + shape_geo。简写场景和道具自动放宽额外字段。
- FX 每帧调用，自行判断生效区间。函数属性 phase 或 JSON 的 phase 选层，默认 fx。cam 阶段返回 (dx,dy)，此时勿画图。

## ctx

| 用途 | 速查 |
|---|---|
| 时间 | f 从 0 开始，fps，当前镜头 [f0,f1)，shot.id、spec。`t(帧号或"hit-8")` 转绝对帧 |
| 取值 | `val(spec,default=None,conv=None,wobble=0,at=None)` 插值，`step(spec,default=None,conv=None,at=None)` 阶跃。at 可指定采样帧。轨道 [[时间,值],…] |
| 开关与位置 | `on(spec,default=False)` 布尔、起始帧、[起,止) 或布尔轨道。`pos(v)` 接 [x,y]、"A.head+[0,-60]" 或坐标轨道 |
| 画笔 | `p.circle(x,y,r,fill)`、`p.ellipse(x,y,rx,ry,fill)`、`p.rect(x,y,w,h,fill,r=0)`、`p.poly(pts,fill)`、`p.line(pts,w,fill,caps=True)` 用世界坐标。颜色可用 "#ffd479" |
| 镜头 | 世界 1920×1080，左上原点，右下为正。cam.cx、cy、zoom、W、H。cam.p(x,y) 和 cam.n(长度) 转输出像素。im 是当前输出图，不要二次缩放 |
| 人物 | `actor('A')` 返回 look、x/y（含 drop 的基点）、s、fc（背影也按 1 计算）、lean、tilt、neck、head、top、mouth、shoulder、read、chest、rest、lap、waist、hip。实际朝向取 look.facing。优先取变换后的点。hands('A') 是腕点列表，hand('A') 取第一只，gaze('A') 取视线目标 |
| 工程 | `film.cast['A']` 是起始 Look。film.motion 可能为 None，有连续动作时可查 .cycles、.point(name,ctx.f) |

## 图层顺序

cam 偏移 → bg → 场景 back → back 道具 → 身体和远臂 → 场景 occlude → front 道具 → front:true 人物身体 → 手持物 → 近臂 → over 道具 → FX fx → 场景 glow → 道具 glow → FX glow → post → stamp → top → 成片字幕。arms:"back" 将近臂及相应手持物提前到身体阶段。

用 `bs.py still <工程> reveal-1 reveal reveal+8` 查提前泄底、接触与遮挡。只看出错的局部，先查拼写、层次和世界坐标。
