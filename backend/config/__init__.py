# Use PyMySQL as the MySQL driver. It is pure Python, so it installs on Render
# without needing the MySQL C libraries that mysqlclient requires.
import pymysql

pymysql.version_info = (2, 2, 7, "final", 0)  # satisfies Django's driver version check
pymysql.install_as_MySQLdb()
