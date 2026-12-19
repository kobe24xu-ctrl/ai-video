# AI Video

在 Python 3.11 或更新版本中安装 `google-api-python-client`。将目标账户邮箱和文件夹 ID 分别设置为环境变量 `VIDEO_DRIVE_EMAIL` 和 `VIDEO_DRIVE_FOLDER`。请在私有环境中配置，勿提交凭据、笔记本输出或媒体文件。

在 Colab 中使用已获目标目录写入权限的 Google Drive v3 客户端调用：

```python
from archive_video import archive
link = archive(service, "output/render.mp4")
```

上传前核对账户，分块上传后核对文件大小、MD5 和父目录。保留本地原件。重复调用会创建新文件。
