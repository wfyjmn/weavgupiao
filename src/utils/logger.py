"""
日志工具模块
提供统一的日志记录功能
"""
import logging
import sys
from pathlib import Path
from config.settings import LogConfig, LOGS_DIR


def get_logger(name: str = None, log_file: str = None) -> logging.Logger:
    """
    获取配置好的日志记录器
    
    Args:
        name: 日志记录器名称，默认为调用模块名
        log_file: 日志文件路径，默认使用配置
        
    Returns:
        日志记录器
    """
    if name is None:
        name = __name__
    
    logger = logging.getLogger(name)
    
    # 避免重复添加处理器
    if logger.handlers:
        return logger
    
    logger.setLevel(getattr(logging, LogConfig.LEVEL))
    
    # 日志格式
    formatter = logging.Formatter(
        fmt=LogConfig.FORMAT,
        datefmt=LogConfig.DATE_FORMAT
    )
    
    # 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # 文件处理器
    if log_file is None:
        log_file = LogConfig.LOG_FILE
    else:
        log_file = Path(log_file)
    
    # 确保日志目录存在
    log_file.parent.mkdir(parents=True, exist_ok=True)
    
    file_handler = logging.handlers.RotatingFileHandler(
        log_file,
        maxBytes=LogConfig.MAX_BYTES,
        backupCount=LogConfig.BACKUP_COUNT,
        encoding='utf-8'
    )
    file_handler.setLevel(getattr(logging, LogConfig.LEVEL))
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    return logger


# 导入 logging.handlers
import logging.handlers
