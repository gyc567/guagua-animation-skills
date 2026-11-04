# 安装 / Installation

需要能够读取本地 Skill 的 Codex。模型和剪辑服务需另行配置；此仓库不安装外部模型或服务。

## 下载

```sh
git clone https://github.com/weibo-job/guagua-animation-skills.git
cd guagua-animation-skills
```

没有 Git 时，可使用仓库页面 Code → Download ZIP，然后解压。

## 安装文件夹

将以下文件夹完整复制到 `~/.codex/skills/`；Windows 常见位置为 `%USERPROFILE%\.codex\skills\`。若设置了自定义 CODEX_HOME，使用该目录下的 skills 文件夹。

```text
guagua-animation-pipeline
character-bible
story-writer
visual-comedy-director
scene-generator
animation-prompt
sound-designer
video-editor
ops-compiler
```

保留各文件夹中的 SKILL.md、agents 和 references。不要把整个仓库当作一个 Skill 放进单一目录。遇到同名技能先比较、备份，尤其是 story-writer 和 video-editor 等通用名称；不要直接覆盖其他项目技能。

启动新聊天后，尝试 `$guagua-animation-pipeline`。找不到时检查目录层级、SKILL.md 是否存在，以及宿主是否重新加载技能。各环节可单独使用；要完整调度则需全部九个。

## 更新与卸载

更新前保存自己修改过的文件，再比较并替换对应技能目录。卸载时仅移走本次安装的九个目录；不要删除项目中的人物图、分镜或成片。

## 工具与费用

先做文字试用，再配置所需图像、视频、音频和剪辑工具。各工具支持参数与计费不同，按实际工具说明和授权执行。不要把账户令牌写进仓库或问题反馈。

## English

Copy the nine complete directories above into your Codex skills directory and start a new chat. Preserve nested files. Check and back up conflicting skill names before installation. Models and editing tools are separate dependencies. Start with a text-only request before paying for media generation. To uninstall, remove only the skill directories you installed, not your project assets.
