import sys
import traceback
import logging

# 配置日志到文件
logging.basicConfig(
    filename='crash_report.log',
    level=logging.INFO,
    format='%(asctime)s %(levelname)s: %(message)s'
)

def run():
    try:
        import main
        import uvicorn
        from config import get_settings
        settings = get_settings()
        
        logging.info("Starting uvicorn server...")
        uvicorn.run(
            "main:app",
            host=settings.backend_host,
            port=settings.backend_port,
            reload=False,
            log_level="info"
        )
    except Exception:
        err = traceback.format_exc()
        logging.error(f"FATAL ERROR:\n{err}")
        print(f"FATAL ERROR:\n{err}", file=sys.stderr)
        with open("fatal_error.txt", "w", encoding="utf-8") as f:
            f.write(err)
        sys.exit(1)

if __name__ == "__main__":
    run()
