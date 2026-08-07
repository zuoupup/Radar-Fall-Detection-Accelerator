"""
Witmem Core Decorator & MetaClass definitions  核心装饰器、元类型定义.
You are not allowed to modify this 请勿修改此文件
"""

import gc
from typing import Callable
from torch.cuda import empty_cache

class SingletonMeta(type):
    _instances = {}
    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            instance = super().__call__(*args, **kwargs)
            cls._instances[cls] = instance
        return cls._instances[cls]

def empty_witmem_cache(func: Callable):
    """Using empty_witmem_cache decorator to clear memory cache, both gpu
    memory and cpu memory will be clear via this function.

    Function which get decorated by this will clear all empty_witmem_cache system cache BEFORE its running.
    Args:
        func (Callable): decorated function
    """
    def _wrapper(*args, **kwargs):
        empty_cache()
        gc.collect()
        return func(*args, **kwargs)
    return _wrapper
