#!/usr/bin/env python3
"""
Script to ingest OpenAPI specifications into the system
"""
import sys
from pathlib import Path
from tqdm import tqdm

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import settings
from src.ingestion.parser import parse_all_specs
from src.ingestion.chunker import Chunker
from src.ingestion.embedder import get_embedder
from src.storage.client import get_qdrant_manager
from src.utils.logger import get_logger

logger = get_logger(__name__)

def main():
    logger.info("Starting ingestion pipeline")
    
    # Parse all specs
    logger.info(f"Parsing specs from: {settings.SPECS_DIR}")
    parsed_specs = parse_all_specs(settings.SPECS_DIR)
    
    if not parsed_specs:
        logger.error("No specs found to process")
        return
    
    # Initialize components
    chunker = Chunker()
    embedder = get_embedder()
    qdrant = get_qdrant_manager()
    
    # Process each spec
    all_chunks = []
    for spec_data in tqdm(parsed_specs, desc="Processing specs"):
        chunks = chunker.process_spec(spec_data)
        all_chunks.extend(chunks)
    
    logger.info(f"Generated {len(all_chunks)} chunks")
    
    # Generate embeddings
    logger.info("Generating embeddings")
    chunk_texts = [chunk.chunk_text for chunk in all_chunks]
    embeddings = embedder.embed_texts(chunk_texts)
    
    # Upsert to Qdrant
    logger.info("Upserting to Qdrant")
    qdrant.upsert_chunks(all_chunks, embeddings.tolist())
    
    logger.info("Ingestion complete!")
    logger.info(f"Total chunks: {len(all_chunks)}")
    logger.info(f"Total specs: {len(parsed_specs)}")

if __name__ == '__main__':
    main()