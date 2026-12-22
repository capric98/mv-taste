# mv-taste

一份面向 Codex 的 [MV 创作与审片指南](SKILL.md)，适用于歌曲 MV、翻唱 MV、动态歌词视频和配套封面。

同一句歌词，第一遍像挽留，最后一遍却像告别。画面该怎么变？`mv-taste` 从实际演唱和编曲出发，先构思整支 MV 的视觉风格和段落变化，再安排镜头和转场，逐字校准歌词的高亮时机。

## 安装

将仓库克隆到 [Codex 的个人技能目录](https://learn.chatgpt.com/docs/build-skills)。

```sh
mkdir -p "$HOME/.agents/skills"
git clone https://github.com/capric98/mv-taste.git "$HOME/.agents/skills/mv-taste"
```

## 使用示例

把音频和歌词放进项目目录，或提供待审看的视频，然后在 Codex 中输入类似的请求。

> 用 `$mv-taste` 给这首翻唱做一支 MV。先听听两遍副歌的区别，再决定画面怎么发展。请自主完成制作和审片。

> 用 `$mv-taste` 检查这版粗剪。歌词整句的起止都对，但有几个字亮得太早。请对照人声找出偏差，标出时间点。

## 创作参考

- [视觉创意](references/visual-ideas.md) · 用沙画、水墨、刮画、光影或舞台调度表现同一段音乐。
- [歌词的造型、动作与同步](references/lyrics.md) · 让歌词参与构图和运镜，按观众看清变化的时刻校准动画。
- [镜头、焦点与影像质感](references/cinematography.md) · 结合乐句设计运镜、移焦、运动拖影和光线变化。
- [Sculta 与 Blender](references/sculta-blender.md) · 判断何时值得批量试做三维造型，选择调用方式并检查导入结果。
