#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fluent Design 数字时钟应用
"""

import sys
import logging
import os
import atexit
from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QCoreApplication

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('clock.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# 确保日志目录存在
log_dir = os.path.dirname('clock.log')
if log_dir and not os.path.exists(log_dir):
    os.makedirs(log_dir, exist_ok=True)

# 全局变量，用于资源清理
clock_app_instance = None
app_instance = None


def cleanup_resources():
    """清理资源"""
    global clock_app_instance, app_instance
    logger.info("开始清理资源...")
    
    try:
        # 清理时钟应用实例
        if clock_app_instance:
            # 停止定时器
            if hasattr(clock_app_instance, 'timer') and clock_app_instance.timer is not None:
                try:
                    clock_app_instance.timer.stop()
                    clock_app_instance.timer.deleteLater()
                except RuntimeError:
                    # 处理定时器已被删除的情况
                    logger.debug("定时器已被删除，跳过清理")
            
            # 清理线程
            if hasattr(clock_app_instance, 'update_checker') and clock_app_instance.update_checker is not None:
                try:
                    clock_app_instance.update_checker.terminate()
                    clock_app_instance.update_checker.wait()
                except RuntimeError:
                    # 处理线程已被删除的情况
                    logger.debug("更新检查线程已被删除，跳过清理")
            
            # 关闭窗口
            try:
                clock_app_instance.close()
            except RuntimeError:
                logger.debug("窗口已被关闭，跳过关闭操作")
            
            # 释放引用
            clock_app_instance = None
        
        # 清理应用实例
        if app_instance:
            try:
                app_instance.quit()
                app_instance = None
                logger.info("应用实例已清理")
            except RuntimeError:
                logger.debug("应用实例已被清理，跳过操作")
    except Exception as e:
        logger.exception(f"清理资源失败: {e}")


# 注册退出处理函数
atexit.register(cleanup_resources)


def main():
    """主函数"""
    global clock_app_instance, app_instance
    
    try:
        logger.info("启动Fluent Clock应用...")
        
        # 创建应用实例
        app_instance = QApplication(sys.argv)
        
        # 设置应用属性
        app_instance.setApplicationName("Fluent Clock")
        app_instance.setApplicationVersion("1.0.0")
        
        # 导入时钟应用类
        from clock_app import ClockApp
        
        # 创建时钟应用实例
        clock_app_instance = ClockApp()
        
        # 运行应用
        logger.info("应用启动成功，进入主循环")
        return_code = app_instance.exec()
        
        logger.info(f"应用退出，返回码: {return_code}")
        return return_code
    except ImportError as e:
        logger.exception(f"导入模块失败: {e}")
        return 1
    except Exception as e:
        logger.exception(f"应用程序启动失败: {e}")
        return 1


if __name__ == "__main__":
    # 捕获所有异常，确保程序不会异常退出
    try:
        sys.exit(main())
    except SystemExit:
        # 正常退出，由atexit处理
        pass
    except Exception as e:
        logger.exception(f"程序异常退出: {e}")
        # 强制清理资源
        cleanup_resources()
        sys.exit(1)
