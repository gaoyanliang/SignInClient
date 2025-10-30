# 使用说明

该签到工具主要面向的使用者是 门诊医生
功能如下：

每天上午、下午两个时间段 内定时弹框提醒医生进行签到。 签到时需输入自己正确的员工号
时间段和提醒间隔支持配置， 如果错签可重新签到（签到时间以第一次签到的时间为准）
具体使用方式右键电脑右下角图标


## 特殊说明

1. 为兼容 X86 和 64位电脑 该工程打包时需要使用32位python 此项目用的 C:/Users/Administrator/AppData/Local/Programs/Python/Python38-32/python.exe -m PyInstaller --clean main.spec
2. 项目中用到了mysql 引用的是 pymysql， 注意不要使用 mysql.connect 打包时容易出现问题，导致打包生成的 exe 无法运行
3. 该项目使用 pyinstaller 进行打包，打包时需要 main.py(主要程序) main.spec(打包时需要的文件) icon.ico(程序图标 需使用ico) 三个文件需在同一目录下，使用如下命令进行打包
4. 使用前需要先在数据库中创建表 sign_record

```shell
C:/Users/Administrator/AppData/Local/Programs/Python/Python38-32/python.exe -m PyInstaller --clean main.spec
```

打包后同目录下出现两个目录，build和dist 最终我们需要的exe会出现在 dist中

使用步骤：

1. 在电脑D盘创建 SignInClient目录, 将 SignInClient.exe 和 setup_autostart.bat 放到该目录下
2. 右键 setup_autostart.bat 以管理员身份运行 将 SignInClient.exe 设置为开机自启动
3. 首次运行会在同目录下自动生成两个文件 config.json(配置文件 弹框提示时间段和间隔) signin_app.log 运行日志




