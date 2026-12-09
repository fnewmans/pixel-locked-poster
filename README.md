# Pixel-Locked Poster · 固定版式海报

想用一张母版批量生成海报、挨个换照片和姓名，或在海报上只改倒计时、年份、二维码中的一项？Pixel-Locked Poster 用黑白蒙版锁定固定区域，在本地合成 PNG。它能逐像素检查蒙版外的画面，也能把人脸等指定区域与等比缩放后的原片比较。可以直接跑 Python 命令行，也可以载入仓库附带的 Codex Skill。

**English** · A local Python tool and Codex Skill for fixed-template posters, including batch poster workflows for events, certificates, and product cards. Replace photos, names, countdowns, dates, or QR codes in designated regions and verify that untouched PNG pixels match the template. Use an original portrait or group photo as a reference when identity and visual consistency matter.

![虚构示例中的固定版式海报](examples/preview.png)

## 可以用在哪些场景

| 任务 | 每张替换的内容 | 从母版复用的内容 |
| --- | --- | --- |
| 跨年活动一人一张海报、嘉宾介绍卡 | 原始肖像、姓名、身份或寄语 | 活动标题、主视觉、赞助标志 |
| 倒计时海报、历年活动回顾 | 倒计时、年份、历史合照 | 标题、边框、底部文案和报名二维码 |
| 证书、获奖海报、参会纪念卡 | 姓名、组别、编号、日期 | 标志、版式、落款 |
| 电商商品图、门店促销海报 | 商品图、价格、门店名或二维码 | 品牌色、活动主题和固定版块 |
| 城市分场、校园活动、多语言物料 | 城市、场次、日期或局部文案 | 同一系列的版式和图形 |
| 检查编辑过的海报 | 用蒙版标出原本打算修改的部分，运行 `verify` | 核对其他区域有没有多改一个像素 |

### Excel 或 CSV 名单怎么批量做？

准备一张母版和一张可编辑区域蒙版。表格每行填一个人的姓名、原片路径和需要替换的文字。用外层脚本为每行准备姓名贴片和 JSON 清单，再逐行调用 `compose`。当前命令按单张海报执行，表格读取、姓名排字和批量循环由外层脚本完成。先用最长姓名和不同宽高比的照片试排，再跑整批。

### 只有一张 PNG，能保住标题和人物原貌吗？

可以用黑白蒙版锁定标题、标志或其他固定内容，用原片直接合成，再对需要保真的人脸区域设定 `photo_checks`。这项验收检查的是与指定原片在相同缩放和位置下的像素一致性。照片裁切、文字排版和扫码效果仍需看成品或实测。

## 五分钟跑一次示例

在仓库根目录运行。需要 Python 3.10 或以上版本。

```sh
python -m pip install -r requirements.txt
python examples/make_demo.py examples/generated
python skills/pixel-locked-poster/scripts/poster.py compose examples/generated/poster.json examples/generated/result.png
python skills/pixel-locked-poster/scripts/poster.py verify examples/generated/poster.json examples/generated/result.png
```

示例把倒计时从 08 改成 07，更新年份并插入程序绘制的风景。命令输出 JSON。返回码 **0** 表示配置的检查全部通过，**1** 表示存在像素差异，**2** 表示输入或文件有问题。报告里的 `outside_mask_bbox` 是违规像素的外接矩形，右边和下边为不包含的坐标。

## 用自己的素材

1. 准备单张 PNG 母版，再做一张同尺寸的黑白灰度 PNG。白色允许改动，黑色逐像素保留。先定好这个范围，再开始换内容。
2. 准备照片、数字贴片等独立素材。有编辑源文件时可以把替换层导出成透明 PNG。母版只有一张平面图时，替换层要能覆盖旧数字或旧照片。请从自己的设计素材取得干净背景，或在局部修补后再做贴片。
3. 编辑清单。路径相对清单所在目录，坐标原点在海报左上角。`at` 是贴片左上角。`width` 可省略，指定时会按比例缩放。`alpha_mask` 可选，用与缩放后贴片同尺寸的灰度 PNG 羽化边缘。叠放顺序按 `layers` 的书写顺序，后写的在上面。
4. 对需要保真的合照，在 `photo_checks` 里用一个或多个画布矩形覆盖人脸和其他关键内容。矩形应在照片的完全不透明区域内，并避开羽化、装饰遮挡和边框。`box` 使用 `[左, 上, 右, 下]`，右边和下边不包含。

```json
{
  "base": "base.png",
  "editable_mask": "editable.png",
  "layers": {
    "group": {"source": "original.jpg", "at": [40, 213], "width": 400},
    "countdown": {"source": "countdown.png", "at": [40, 130]},
    "year": {"source": "year.png", "at": [345, 476]}
  },
  "photo_checks": [{"layer": "group", "box": [60, 250, 415, 400]}]
}
```

`compose` 将所有贴片裁进白区，先验收临时 PNG，再写入指定文件。检查失败时保留已有文件。也可以用其他编辑器合成，再用 `verify` 验收同尺寸的 PNG。只验收母版固定区时，清单里保留 `base` 和 `editable_mask` 即可。

逐像素检查比较解码后的 RGBA 通道，包括透明度。照片比较基于清单里指定的源文件和缩放位置，推荐统一 Pillow 版本以便跨机器比较缩放结果。检查只能证明指定区域与给定照片一致，照片来源、人物是否裁掉、文字是否正确及二维码是否能扫仍需预览或实测。避免用 JPEG 当验收输出，以免压缩改写固定区。

## 作为 Codex Skill 使用

将 [skills/pixel-locked-poster](skills/pixel-locked-poster) 整个目录复制到目标项目的 `.agents/skills/` 下。在该项目安装 Pillow 后，开启新会话并用 `$pixel-locked-poster` 调用。Skill 和命令行工具共用一份脚本。 [Codex Skill 安装方式](https://developers.openai.com/api/reference/cli)

## 测试与许可

```sh
python -m unittest discover -s tests -v
```

项目按 [MIT 许可](LICENSE) 免费开源。命令行在本地执行，无需 API 密钥。
