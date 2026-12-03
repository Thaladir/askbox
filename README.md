# 匿名提问箱

一个可以自己部署的中文提问箱。建好箱子，把链接或二维码发给朋友，就能收到问题。朋友用账号化名提问，箱主可以私下回答，也可以让问答出现在公开分享页。界面采用水墨配色，手机浏览器也能使用。

## 谁能看到问题？

| 状态 | 箱主 | 提问者 | 其他访客 |
| --- | --- | --- | --- |
| 刚提交的问题 | 可见 | 可在「我的提问」查看 | 不可见 |
| 私下回答 | 可见 | 可查看回答 | 不可见 |
| 公开回答 | 可见 | 可见 | 可看到问题、回答和提问化名 |

箱主可以撤回公开、暂停收题和删除问题。系统按账号判断箱主身份，箱主只能给别人的箱子提问。每个问题最多 500 字，每条回答最多 2000 字，每个账号每分钟最多提交 3 个问题。

## 本地运行

项目使用 Flask 和 SQLite。下面的命令适用于装有 Python 3.11 的 macOS 或 Linux，在仓库根目录执行。

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export BOX_FONT="$PWD/fonts/NotoSansCJKsc-Regular.otf"
python app.py
```

打开 `http://127.0.0.1:8371/`，注册账号并保存只展示一次的 8 位恢复码。创建提问箱后，在管理页复制链接或保存二维码海报。要在本地体验提问流程，用另一浏览器窗口登录第二个账号，再打开分享链接。

## 部署到 PythonAnywhere

1. 在 Bash 控制台把仓库克隆到 `~/askbox`。在仓库的 **Code** 菜单复制 HTTPS 克隆地址，替换下面第一行的占位文字。

   ```bash
   git clone '替换为仓库的 HTTPS 克隆地址' ~/askbox
   python3.11 -m venv ~/askbox-venv
   ~/askbox-venv/bin/python -m pip install -r ~/askbox/requirements.txt
   ```

2. 在 **Web** 中新建应用，选择 **Manual configuration** 和 **Python 3.11**。将 **Virtualenv** 设为 `/home/你的用户名/askbox-venv`，替换为自己的实际用户名。
3. 打开 Web 面板指定的 **WSGI configuration file**，用 [项目的 WSGI 入口](deploy/pythonanywhere/wsgi.py) 全文替换并保存。默认分享域名适用于美国站。欧洲站或自定义域名需要将 `PUBLIC_BASE_URL` 改为面板显示的实际 HTTPS 地址。
4. 点击 **Reload**，打开网站建箱，再用手机扫描海报，确认二维码指向自己的线上分享页。

## 其他 Linux 服务器

在项目根目录安装好依赖后，可以用 Gunicorn 启动服务。请将示例域名换成自己的域名，通过提供 HTTPS 的反向代理转发至 `127.0.0.1:8371`，并用 systemd 等进程管理器运行服务。

```bash
PUBLIC_BASE_URL=https://box.example.com BOX_FONT="$PWD/fonts/NotoSansCJKsc-Regular.otf" \
  .venv/bin/gunicorn -w 1 -b 127.0.0.1:8371 app:app
```

## 数据与备份

本地数据默认位于 `instance/`。PythonAnywhere 的 WSGI 配置使用 `~/askbox-data/`，更新代码时可继续使用同一份数据。该目录中的数据库、备份和 `session.key` 都应保存在私有位置。

在 PythonAnywhere 可运行以下命令创建数据库快照。本地部署则在项目根目录运行 `.venv/bin/python backup.py`。自定义数据目录时，请将 `BOX_DATA` 设为运行应用时使用的目录。

```bash
BOX_DATA="$HOME/askbox-data" ~/askbox-venv/bin/python ~/askbox/backup.py
```

备份脚本保留最近七个有备份的日期，同一天再次运行会更新当天的副本。需要每日备份时，将命令加入定时任务。请另行备份会话签名密钥 `session.key`。

## 许可

项目代码使用 [MIT 许可证](LICENSE)。随项目分发的 Noto Sans CJK 简体中文字体使用 [SIL Open Font License 1.1](fonts/OFL.txt)。
