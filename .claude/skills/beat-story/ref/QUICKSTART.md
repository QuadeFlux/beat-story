# 首版速查

已有工程直接改 film.json。新片选一个骨架，指定片长和原曲位置时一次带上。下文 bs.py 前补项目 Python 和脚本路径。

```text
bs.py new episodes/demo --recipe short --music "music/song.flac" --seconds 20 --climax 50 --reveal-pos 0.8 --brief --extras
bs.py still episodes/demo try-7 hold reveal react
bs.py build episodes/demo
```

中间先改 film.json。自动选段省略 --climax，锁起点用 --start 32。--brief 仅收短初排报告。--extras 可省，复制一份可改的 custom.py，不会自动改镜头。普通故事无需扩展。

- 先改 title、note、cast 和 cues 的 action、sound，再改 shots 和 captions。角色造型放 cast，动作放每镜 actors。1920×1080 世界坐标，左上为原点。
- cue 的 pos 是相对进度。物体在 hit 落地，准备写 hit-8，回弹写 hit+6。时间偏移单位是帧。轨道写 [[时间,值],…]，首尾保持。切镜的 from 用 cue 名。字幕例 `{"from":"try","to":"hold","text":"他已经翻了十页。","key":"十页"}`。
- 按需查 `bs.py ref actor props`，单片扩展查 `bs.py ref custom`。点名某个时刻才用 `bs.py onsets "music/song.flac" 49.5 50.25` 复查起音。查已排落点用 `bs.py beats episodes/demo reveal`。

## 翻页示例

仅配合 short + --extras。以下对象放进 shots 数组，替换全部占位镜头。A 用 profile、short、glasses:true。另改字幕和声音，让观众先以为他在读书，露出风扇才知道谁在翻页。

```json
{
  "id":"desk","from":"open","set":"reading","variant":"night",
  "cam":[["open",[665,525,1.65]],["reveal-1",[665,525,1.65]],["reveal",[960,540,1]]],
  "actors":[{"who":"A","at":"reading.seat+[-80,0]","arms":"back","hands":[["try",[840,660]],["hold",[950,712]],["reveal",[950,712]],["react",[840,660]]],
    "eyes":[["open","open"],["hold","closed"],["react","open"]],
    "slump":[["try",0],["hold",0.92],["reveal",0.92],["react",0]],
    "glasses_slip":[["try",0],["hold",0.8],["react",1]]}],
  "props":[{"type":"page","at":"reading.desk","hits":["try","turn","reveal"]},
    {"type":"fan","at":[1440,690],"speed":1.4},
    {"type":"divider","at":[1220,690]}],
  "fx":[{"type":"rays","at":"reveal","center":[1440,520]}]
}
```
