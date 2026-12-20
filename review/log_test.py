from backend.core.logger import configure_logging,get_logger

if __name__ == '__main__':
    configure_logging()

    log = get_logger("qa")
    log.debug(event="666",msg="演示debug日志")
    log.info("888",msg="info日志演示")
    log.error("999",msg="error日志演示")