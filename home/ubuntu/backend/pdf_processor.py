"""
PDF Processing Module
Handles PDF text extraction and embedding generation
"""

import os
import logging
from typing import List, Dict, Any
from PyPDF2 import PdfReader
from sentence_transformers import SentenceTransformer
import numpy as np
import faiss
import json
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PDFProcessor:
    def __init__(self):
        """Initialize PDF processor with OpenAI client and FAISS index"""
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        self.embedding_dimension = 384  # all-MiniLM-L6-v2 dimension
        self.index = None
        self.metadata = []
        self.index_file = "embeddings_index.faiss"
        self.metadata_file = "embeddings_metadata.json"
        
        # Load existing index if available
        self.load_index()
    
    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """
        Extract text content from PDF file
        
        Args:
            pdf_path (str): Path to the PDF file
            
        Returns:
            str: Extracted text content
        """
        try:
            logger.info(f"Extracting text from PDF: {pdf_path}")
            
            with open(pdf_path, 'rb') as file:
                pdf_reader = PdfReader(file)
                text_content = ""
                
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        page_text = page.extract_text()
                        text_content += f"\n--- Page {page_num + 1} ---\n{page_text}\n"
                    except Exception as e:
                        logger.warning(f"Error extracting text from page {page_num + 1}: {e}")
                        continue
                
                logger.info(f"Successfully extracted {len(text_content)} characters from {len(pdf_reader.pages)} pages")
                return text_content.strip()
                
        except Exception as e:
            logger.error(f"Error extracting text from PDF {pdf_path}: {e}")
            raise
    
    def chunk_text(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
        """
        Split text into overlapping chunks for better embedding quality
        
        Args:
            text (str): Input text to chunk
            chunk_size (int): Maximum size of each chunk
            overlap (int): Number of characters to overlap between chunks
            
        Returns:
            List[str]: List of text chunks
        """
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            
            # Try to break at sentence boundary
            if end < len(text):
                # Look for sentence endings within the last 100 characters
                sentence_end = text.rfind('.', start, end)
                if sentence_end > start + chunk_size - 100:
                    end = sentence_end + 1
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - overlap
            if start >= len(text):
                break
        
        logger.info(f"Split text into {len(chunks)} chunks")
        return chunks
    
    def generate_embeddings(self, text_chunks: List[str]) -> List[List[float]]:
        """
        Generate embeddings for text chunks using OpenAI API
        
        Args:
            text_chunks (List[str]): List of text chunks
            
        Returns:
            List[List[float]]: List of embedding vectors
        """
        try:
            logger.info(f"Generating embeddings for {len(text_chunks)} chunks")
            
            embeddings = []
            batch_size = 100  # Process in batches to avoid rate limits
            
            for i in range(0, len(text_chunks), batch_size):
                batch = text_chunks[i:i + batch_size]
                
                batch_embeddings = self.model.encode(batch).tolist()
                embeddings.extend(batch_embeddings)
                
                logger.info(f"Generated embeddings for batch {i//batch_size + 1}/{(len(text_chunks) + batch_size - 1)//batch_size}")
            
            logger.info(f"Successfully generated {len(embeddings)} embeddings")
            return embeddings
            
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            raise
    
    def load_index(self):
        """Load existing FAISS index and metadata"""
        try:
            if os.path.exists(self.index_file) and os.path.exists(self.metadata_file):
                self.index = faiss.read_index(self.index_file)
                with open(self.metadata_file, 'r') as f:
                    self.metadata = json.load(f)
                logger.info(f"Loaded existing index with {self.index.ntotal} vectors")
            else:
                # Create new index
                self.index = faiss.IndexFlatIP(self.embedding_dimension)  # Inner product for cosine similarity
                self.metadata = []
                logger.info("Created new FAISS index")
        except Exception as e:
            logger.error(f"Error loading index: {e}")
            # Create new index on error
            self.index = faiss.IndexFlatIP(self.embedding_dimension)
            self.metadata = []
    
    def save_index(self):
        """Save FAISS index and metadata to disk"""
        try:
            faiss.write_index(self.index, self.index_file)
            with open(self.metadata_file, 'w') as f:
                json.dump(self.metadata, f, indent=2)
            logger.info(f"Saved index with {self.index.ntotal} vectors")
        except Exception as e:
            logger.error(f"Error saving index: {e}")
            raise
    
    def add_embeddings_to_index(self, embeddings: List[List[float]], 
                               text_chunks: List[str], file_info: Dict[str, Any]):
        """
        Add embeddings to FAISS index with metadata
        
        Args:
            embeddings (List[List[float]]): List of embedding vectors
            text_chunks (List[str]): Corresponding text chunks
            file_info (Dict[str, Any]): File metadata
        """
        try:
            # Normalize embeddings for cosine similarity
            embeddings_array = np.array(embeddings, dtype=np.float32)
            faiss.normalize_L2(embeddings_array)
            
            # Add to index
            start_id = self.index.ntotal
            self.index.add(embeddings_array)
            
            # Add metadata
            for i, (embedding, chunk) in enumerate(zip(embeddings, text_chunks)):
                metadata_entry = {
                    "id": start_id + i,
                    "file_name": file_info["file_name"],
                    "file_path": file_info["file_path"],
                    "chunk_index": i,
                    "text": chunk,
                    "timestamp": datetime.now().isoformat(),
                    "file_size": file_info.get("file_size", 0),
                    "total_chunks": len(text_chunks)
                }
                self.metadata.append(metadata_entry)
            
            # Save updated index
            self.save_index()
            
            logger.info(f"Added {len(embeddings)} embeddings to index. Total vectors: {self.index.ntotal}")
            
        except Exception as e:
            logger.error(f"Error adding embeddings to index: {e}")
            raise
    
    def process_pdf(self, pdf_path: str, file_name: str) -> Dict[str, Any]:
        """
        Complete PDF processing pipeline: extract text, generate embeddings, store in index
        
        Args:
            pdf_path (str): Path to PDF file
            file_name (str): Original filename
            
        Returns:
            Dict[str, Any]: Processing results
        """
        try:
            logger.info(f"Starting PDF processing for: {file_name}")
            
            # Extract text
            text_content = self.extract_text_from_pdf(pdf_path)
            
            if not text_content.strip():
                raise ValueError("No text content extracted from PDF")
            
            # Chunk text
            text_chunks = self.chunk_text(text_content)
            
            # Generate embeddings
            embeddings = self.generate_embeddings(text_chunks)
            
            # Prepare file info
            file_info = {
                "file_name": file_name,
                "file_path": pdf_path,
                "file_size": os.path.getsize(pdf_path)
            }
            
            # Add to index
            self.add_embeddings_to_index(embeddings, text_chunks, file_info)
            
            result = {
                "status": "success",
                "file_name": file_name,
                "text_length": len(text_content),
                "chunks_count": len(text_chunks),
                "embeddings_count": len(embeddings),
                "total_vectors_in_index": self.index.ntotal,
                "timestamp": datetime.now().isoformat()
            }
            
            logger.info(f"Successfully processed PDF: {file_name}")
            return result
            
        except Exception as e:
            logger.error(f"Error processing PDF {file_name}: {e}")
            return {
                "status": "error",
                "file_name": file_name,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    def search_similar(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Search for similar text chunks based on query
        
        Args:
            query (str): Search query
            top_k (int): Number of top results to return
            
        Returns:
            List[Dict[str, Any]]: List of similar chunks with metadata
        """
        try:
            if self.index.ntotal == 0:
                return []
            
            # Generate query embedding
            query_embedding = np.array([self.model.encode(query)], dtype=np.float32)
            faiss.normalize_L2(query_embedding)
            
            # Search
            scores, indices = self.index.search(query_embedding, min(top_k, self.index.ntotal))
            
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx < len(self.metadata):
                    result = self.metadata[idx].copy()
                    result["similarity_score"] = float(score)
                    results.append(result)
            
            return results
            
        except Exception as e:
            logger.error(f"Error searching similar chunks: {e}")
            return []

# Global processor instance
pdf_processor = PDFProcessor()
