"""
装饰器工具模块
提供常用的装饰器函数
"""
import time
import functools
from datetime import timedelta


def timer(func):
    """
    计时装饰器：计算函数执行时间
    
    Args:
        func: 被装饰的函数
        
    Returns:
        装饰后的函数
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        result = func(*args, **kwargs)
        end_time = time.time()
        
        elapsed = end_time - start_time
        if elapsed < 60:
            print(f"{func.__name__} 执行时间: {elapsed:.2f} 秒")
        else:
            delta = timedelta(seconds=int(elapsed))
            print(f"{func.__name__} 执行时间: {delta}")
        
        return result
    return wrapper


def cached(max_size=128):
    """
    简单的内存缓存装饰器
    
    Args:
        max_size: 最大缓存数量
        
    Returns:
        装饰后的函数
    """
    def decorator(func):
        cache = {}
        
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 生成缓存键
            key = (args, frozenset(kwargs.items()))
            
            if key in cache:
                print(f"从缓存读取: {func.__name__}")
                return cache[key]
            
            result = func(*args, **kwargs)
            
            # 限制缓存大小
            if len(cache) >= max_size:
                cache.popitem()
            
            cache[key] = result
            return result
        
        # 清除缓存的方法
        wrapper.clear_cache = lambda: cache.clear()
        
        return wrapper
    return decorator


def retry(max_attempts=3, delay=1):
    """
    重试装饰器：函数失败时自动重试
    
    Args:
        max_attempts: 最大尝试次数
        delay: 重试间隔（秒）
        
    Returns:
        装饰后的函数
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_attempts:
                        print(f"{func.__name__} 第 {attempt} 次尝试失败，{delay} 秒后重试...")
                        time.sleep(delay)
                    else:
                        print(f"{func.__name__} 已尝试 {max_attempts} 次，全部失败")
                        raise last_exception
        return wrapper
    return decorator
