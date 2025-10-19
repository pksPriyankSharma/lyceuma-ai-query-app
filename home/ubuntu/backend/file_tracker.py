"""
File Tracking Module
Handles tracking of uploaded files and their processing status using SQLite
"""

import sqlite3
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from enum import Enum
import os
import threading

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FileStatus(Enum):
    """File processing status enumeration"""
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    QUEUED = "queued"

class FileTracker:
    def __init__(self, db_path: str = "file_tracking.db"):
        """
        Initialize file tracker with SQLite database
        
        Args:
            db_path (str): Path to SQLite database file
        """
        self.db_path = db_path
        self.lock = threading.Lock()
        self.init_database()
    
    def init_database(self):
        """Initialize SQLite database with required tables"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Create files table
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS files (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        filename TEXT NOT NULL,
                        original_filename TEXT NOT NULL,
                        file_path TEXT NOT NULL,
                        file_size INTEGER NOT NULL,
                        mime_type TEXT,
                        uploaded_by INTEGER,
                        upload_timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                        status TEXT NOT NULL DEFAULT 'uploaded',
                        processing_start_time DATETIME,
                        processing_end_time DATETIME,
                        error_message TEXT,
                        chunks_count INTEGER DEFAULT 0,
                        embeddings_count INTEGER DEFAULT 0,
                        text_length INTEGER DEFAULT 0,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Create processing_logs table for detailed logging
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS processing_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        file_id INTEGER NOT NULL,
                        log_level TEXT NOT NULL,
                        message TEXT NOT NULL,
                        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (file_id) REFERENCES files (id)
                    )
                ''')
                
                # Create indexes for better performance
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_files_status ON files (status)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_files_uploaded_by ON files (uploaded_by)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_processing_logs_file_id ON processing_logs (file_id)')
                
                conn.commit()
                logger.info("Database initialized successfully")
                
        except Exception as e:
            logger.error(f"Error initializing database: {e}")
            raise
    
    def add_file(self, filename: str, original_filename: str, file_path: str, 
                 file_size: int, mime_type: str = None, uploaded_by: int = None) -> int:
        """
        Add a new file record to the database
        
        Args:
            filename (str): Stored filename
            original_filename (str): Original filename from upload
            file_path (str): Full path to stored file
            file_size (int): File size in bytes
            mime_type (str): MIME type of the file
            uploaded_by (int): User ID who uploaded the file
            
        Returns:
            int: File ID
        """
        try:
            with self.lock:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    
                    cursor.execute('''
                        INSERT INTO files (
                            filename, original_filename, file_path, file_size, 
                            mime_type, uploaded_by, status
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (filename, original_filename, file_path, file_size, 
                          mime_type, uploaded_by, FileStatus.UPLOADED.value))
                    
                    file_id = cursor.lastrowid
                    conn.commit()
                    
                    self.log_processing_event(file_id, "INFO", f"File uploaded: {original_filename}")
                    logger.info(f"Added file record: {original_filename} (ID: {file_id})")
                    
                    return file_id
                    
        except Exception as e:
            logger.error(f"Error adding file record: {e}")
            raise
    
    def update_file_status(self, file_id: int, status: FileStatus, 
                          error_message: str = None, **kwargs):
        """
        Update file processing status
        
        Args:
            file_id (int): File ID
            status (FileStatus): New status
            error_message (str): Error message if status is FAILED
            **kwargs: Additional fields to update
        """
        try:
            with self.lock:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    
                    # Build update query dynamically
                    update_fields = ["status = ?", "updated_at = CURRENT_TIMESTAMP"]
                    values = [status.value]
                    
                    if status == FileStatus.PROCESSING:
                        update_fields.append("processing_start_time = CURRENT_TIMESTAMP")
                    elif status in [FileStatus.COMPLETED, FileStatus.FAILED]:
                        update_fields.append("processing_end_time = CURRENT_TIMESTAMP")
                    
                    if error_message:
                        update_fields.append("error_message = ?")
                        values.append(error_message)
                    
                    # Add any additional fields
                    for field, value in kwargs.items():
                        if field in ['chunks_count', 'embeddings_count', 'text_length']:
                            update_fields.append(f"{field} = ?")
                            values.append(value)
                    
                    values.append(file_id)
                    
                    query = f"UPDATE files SET {', '.join(update_fields)} WHERE id = ?"
                    cursor.execute(query, values)
                    conn.commit()
                    
                    # Log the status change
                    log_message = f"Status changed to {status.value}"
                    if error_message:
                        log_message += f": {error_message}"
                    
                    self.log_processing_event(file_id, "INFO", log_message)
                    logger.info(f"Updated file {file_id} status to {status.value}")
                    
        except Exception as e:
            logger.error(f"Error updating file status: {e}")
            raise
    
    def log_processing_event(self, file_id: int, log_level: str, message: str):
        """
        Log a processing event for a file
        
        Args:
            file_id (int): File ID
            log_level (str): Log level (INFO, WARNING, ERROR)
            message (str): Log message
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO processing_logs (file_id, log_level, message)
                    VALUES (?, ?, ?)
                ''', (file_id, log_level, message))
                
                conn.commit()
                
        except Exception as e:
            logger.error(f"Error logging processing event: {e}")
    
    def get_file_by_id(self, file_id: int) -> Optional[Dict[str, Any]]:
        """
        Get file record by ID
        
        Args:
            file_id (int): File ID
            
        Returns:
            Optional[Dict[str, Any]]: File record or None
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                cursor.execute('SELECT * FROM files WHERE id = ?', (file_id,))
                row = cursor.fetchone()
                
                if row:
                    return dict(row)
                return None
                
        except Exception as e:
            logger.error(f"Error getting file by ID: {e}")
            return None
    
    def get_files_by_status(self, status: FileStatus) -> List[Dict[str, Any]]:
        """
        Get all files with a specific status
        
        Args:
            status (FileStatus): File status to filter by
            
        Returns:
            List[Dict[str, Any]]: List of file records
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                cursor.execute('SELECT * FROM files WHERE status = ? ORDER BY upload_timestamp', 
                             (status.value,))
                rows = cursor.fetchall()
                
                return [dict(row) for row in rows]
                
        except Exception as e:
            logger.error(f"Error getting files by status: {e}")
            return []
    
    def get_files_by_user(self, user_id: int, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Get files uploaded by a specific user
        
        Args:
            user_id (int): User ID
            limit (int): Maximum number of files to return
            
        Returns:
            List[Dict[str, Any]]: List of file records
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT * FROM files WHERE uploaded_by = ? 
                    ORDER BY upload_timestamp DESC LIMIT ?
                ''', (user_id, limit))
                rows = cursor.fetchall()
                
                return [dict(row) for row in rows]
                
        except Exception as e:
            logger.error(f"Error getting files by user: {e}")
            return []
    
    def get_processing_logs(self, file_id: int) -> List[Dict[str, Any]]:
        """
        Get processing logs for a file
        
        Args:
            file_id (int): File ID
            
        Returns:
            List[Dict[str, Any]]: List of log entries
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT * FROM processing_logs WHERE file_id = ? 
                    ORDER BY timestamp DESC
                ''', (file_id,))
                rows = cursor.fetchall()
                
                return [dict(row) for row in rows]
                
        except Exception as e:
            logger.error(f"Error getting processing logs: {e}")
            return []
    
    def get_processing_statistics(self) -> Dict[str, Any]:
        """
        Get overall processing statistics
        
        Returns:
            Dict[str, Any]: Statistics summary
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                
                # Get counts by status
                cursor.execute('''
                    SELECT status, COUNT(*) as count 
                    FROM files 
                    GROUP BY status
                ''')
                status_counts = dict(cursor.fetchall())
                
                # Get total files and size
                cursor.execute('''
                    SELECT 
                        COUNT(*) as total_files,
                        SUM(file_size) as total_size,
                        SUM(chunks_count) as total_chunks,
                        SUM(embeddings_count) as total_embeddings
                    FROM files
                ''')
                totals = cursor.fetchone()
                
                # Get recent activity (last 24 hours)
                cursor.execute('''
                    SELECT COUNT(*) as recent_uploads
                    FROM files 
                    WHERE upload_timestamp > datetime('now', '-1 day')
                ''')
                recent_uploads = cursor.fetchone()[0]
                
                return {
                    "status_counts": status_counts,
                    "total_files": totals[0] or 0,
                    "total_size_bytes": totals[1] or 0,
                    "total_chunks": totals[2] or 0,
                    "total_embeddings": totals[3] or 0,
                    "recent_uploads_24h": recent_uploads,
                    "timestamp": datetime.now().isoformat()
                }
                
        except Exception as e:
            logger.error(f"Error getting processing statistics: {e}")
            return {}
    
    def cleanup_old_files(self, days: int = 30) -> int:
        """
        Clean up old file records and associated files
        
        Args:
            days (int): Number of days to keep files
            
        Returns:
            int: Number of files cleaned up
        """
        try:
            with self.lock:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    
                    # Get old files
                    cursor.execute('''
                        SELECT id, file_path FROM files 
                        WHERE upload_timestamp < datetime('now', '-{} days')
                    '''.format(days))
                    old_files = cursor.fetchall()
                    
                    cleaned_count = 0
                    for file_id, file_path in old_files:
                        try:
                            # Delete physical file
                            if os.path.exists(file_path):
                                os.remove(file_path)
                            
                            # Delete database records
                            cursor.execute('DELETE FROM processing_logs WHERE file_id = ?', (file_id,))
                            cursor.execute('DELETE FROM files WHERE id = ?', (file_id,))
                            
                            cleaned_count += 1
                            
                        except Exception as e:
                            logger.warning(f"Error cleaning up file {file_id}: {e}")
                    
                    conn.commit()
                    logger.info(f"Cleaned up {cleaned_count} old files")
                    return cleaned_count
                    
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
            return 0

# Global file tracker instance
file_tracker = FileTracker()
