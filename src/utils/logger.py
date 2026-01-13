import logging
import sys
from datetime import datetime
from config.settings import settings

def get_logger(name: str) -> logging.Logger:
    """Get configured logger with both console and file handlers"""
    logger = logging.getLogger(name)
    
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        
        # File handler
        log_dir = settings.LOG_DIR
        log_dir.mkdir(parents=True, exist_ok=True)
        
        # Create log file with date in filename
        log_filename = f"service-discovery-rag-{datetime.now().strftime('%Y-%m-%d')}.log"
        log_file = log_dir / log_filename
        
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger