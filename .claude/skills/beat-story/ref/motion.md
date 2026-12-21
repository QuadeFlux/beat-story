# 把节奏分给不同动作

先挑一个主动作，例如书落桌。主撞击对鼓点，肩膀稍后缩，吊饰继续晃，最后停笔留空。别把每拍都塞满。

film.json 顶层可选字段示例（需已有 open、hit1、freeze 三个递增 cue）

```json
{"motion":{"hits":{"hit1":0.8},"lens":0.6,"cycles":{"scribble":{"kind":"write","marks":["open","hit1","freeze"],"rate":[1,2],"at":[947,645],"span":94,"lift":18,"sound":true,"db":1.7}}}}
```

- 演员写 `"hands":["scribble","A.rest"]` 引用轨迹，笔跟随手。cycles 的 at 是手的位置，笔尖在手下方约 40 px，所以 at 的 y 要比纸面高；build 会给出让笔尖落在纸上的 at。循环名用唯一标识符。write 写字，wipe 单程擦拭，type 敲键。rate 是每拍动作数，单值或每段一个。各段按估算速度取整后均分，最多约每秒七次，无稳定速度时每段一次。motion.csv 记录细分动作，不能宣称每笔都是测得的鼓点。接近主撞击时自动避让连续拟音（85ms）。
- hits 是 cue 到力度的映射。lens 控制镜头震动，演员 react 控制受惊，三者范围均为 0–3。react 写在镜头 actors 里的那个演员上，不写在 cast。
- 联动小物：任何道具都可加 `"kick": 0–300`（主撞击时向上弹的像素）。pencilcup 只要 at（杯底中心），颜色固定，换画风时在 custom.py 另画；charm 用 at（挂点）、length（绳长，默认 160）、strength（摆幅倍数，默认 1）、color。study 的 variant 可设 midnight。撞击声仍在主 cue 配置。
- 抛书在同一镜内给 book 加 `"at":"b6.top","toss":{"from":"B.hand+[24,10]","release":"react-17","land":"react","arc":44}`，需先有 B、b6 和 react 事件。检查离手、落下和落后几帧，避免双份道具。
- 完整例子见 templates/homework 和 templates/window。换歌后检查各段时长、镜头边界和落点，过短时调整分段。
