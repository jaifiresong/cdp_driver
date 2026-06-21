import io
import sys
from logging.config import dictConfig
from pathlib import Path

# 确保 Windows 控制台输出使用 UTF-8，避免中文乱码
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

_LOG_DIR = Path(__file__).parent.parent / "logs"
_LOG_DIR.mkdir(parents=True, exist_ok=True)

_LOGGING_CONFIG = {
    'version': 1,  # 必须是 1，这是 logging 配置字典的版本号（Python logging 标准）

    'disable_existing_loggers': False,  # 非常重要！False 表示不自动禁用已存在的 logger
    # 如果设为 True，会关闭所有未在下面显式定义的 logger（包括 Django 内置的），容易导致日志全部消失

    # 定义日志格式（formatter），相当于模板
    # %(asctime)s     : 时间戳，例如 2026-01-28 15:30:45,123
    # %(levelname)s   : 日志级别，如 INFO、WARNING、ERROR
    # %(name)s        : logger 的名字，例如 asyncio、django.request、access
    # %(message)s     : 实际日志内容
    # %(module)s      : 模块
    # %(funcName)s    : 函数
    # %(lineno)d      : 行号
    # %(pathname)s    : 文件路径
    'formatters': {
        'verbose': {
            'format': '%(asctime)s [%(levelname)s] %(module)s@%(funcName)s:%(lineno)d %(message)s',
        },
        'simple': {
            'format': '%(asctime)s [%(levelname)s] %(module)s@%(funcName)s:%(lineno)d %(message)s',
        },
    },

    # 定义日志输出目的地（handler）
    'handlers': {
        'console': {  # 输出到控制台（stdout/stderr）
            'level': 'INFO',  # 只输出 INFO 及以上级别（INFO、WARNING、ERROR、CRITICAL）
            'class': 'logging.StreamHandler',  # 标准流输出 handler
            'formatter': 'simple',  # 使用上面定义的 simple 格式
        },

        'cdp_driver': {
            'level': 'DEBUG',
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': f'{_LOG_DIR}/cdp_driver.log',
            'encoding': 'utf-8',
            'maxBytes': 10 * 1024 * 1024,
            'backupCount': 5,
            'formatter': 'verbose',
        },
    },

    'loggers': {
        'root': {
            'handlers': ['console'],
            'level': 'INFO',  # 关键：设为 INFO
        },

        'cdp_driver': {
            'handlers': ['console', 'cdp_driver'],
            'level': 'DEBUG',
            'propagate': False,
        },
    },
}

dictConfig(_LOGGING_CONFIG)
