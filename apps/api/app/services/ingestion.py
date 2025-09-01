"""
File ingestion service for processing various document formats
"""
import asyncio
import io
import json
import logging
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from uuid import uuid4

import aiofiles
from fastapi import UploadFile
from PIL import Image
import PyPDF2
from docx import Document
import markdown
import xml.etree.ElementTree as ET

from app.core.config import get_settings
from app.core.exceptions import ProcessingError, ValidationError
from app.models import Asset
from app.services.storage import StorageService

logger = logging.getLogger(__name__)
settings = get_settings()


class FileIngestionService:
    """Service for processing uploaded files and extracting content"""
    
    def __init__(self, storage_service: StorageService):
        self.storage_service = storage_service
        self.supported_types = {
            'text/plain': self._process_txt,
            'application/pdf': self._process_pdf,
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document': self._process_docx,
            'text/markdown': self._process_markdown,
            'application/vnd.xmind.workbook': self._process_xmind,
            'image/png': self._process_image,
            'image/jpeg': self._process_image,
            'application/vnd.openxmlformats-officedocument.presentationml.presentation': self._process_pptx,
        }
        
    async def process_file(
        self, 
        file: UploadFile, 
        user_id: str, 
        organization_id: str,
        options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Process uploaded file and extract content"""
        
        if not file.content_type or file.content_type not in self.supported_types:
            raise ValidationError(
                f"Unsupported file type: {file.content_type}. "
                f"Supported types: {list(self.supported_types.keys())}"
            )
        
        if not file.size or file.size > 50 * 1024 * 1024:  # 50MB limit
            raise ValidationError("File size must be between 1 byte and 50MB")
        
        try:
            # Generate unique filename
            file_extension = Path(file.filename or "").suffix
            unique_filename = f"{uuid4()}{file_extension}"
            
            # Read file content
            content = await file.read()
            
            # Store file
            storage_path = f"uploads/{organization_id}/{unique_filename}"
            public_url = await self.storage_service.upload_file(
                content, storage_path, file.content_type
            )
            
            # Create asset record
            asset = Asset(
                organization_id=organization_id,
                uploader_id=user_id,
                filename=unique_filename,
                original_filename=file.filename or unique_filename,
                content_type=file.content_type,
                size_bytes=file.size,
                storage_path=storage_path,
                public_url=public_url,
                metadata=options or {}
            )
            
            # Process content based on file type
            processor = self.supported_types[file.content_type]
            extracted_content = await processor(content, options or {})
            
            return {
                "asset": asset,
                "extracted_content": extracted_content,
                "ingest_id": str(asset.id),
                "status": "completed"
            }
            
        except Exception as e:
            logger.error(f"File processing failed: {e}", exc_info=True)
            raise ProcessingError(f"Failed to process file: {str(e)}")
    
    async def _process_txt(self, content: bytes, options: Dict[str, Any]) -> Dict[str, Any]:
        """Process plain text file"""
        try:
            text = content.decode('utf-8')
            
            # Simple structure detection
            lines = text.split('\n')
            paragraphs = [line.strip() for line in lines if line.strip()]
            
            # Detect potential headings (lines that are shorter and followed by longer content)
            headings = []
            content_blocks = []
            
            for i, para in enumerate(paragraphs):
                if len(para) < 100 and i < len(paragraphs) - 1:
                    # Potential heading
                    headings.append({
                        "text": para,
                        "level": 1,
                        "position": i
                    })
                else:
                    content_blocks.append({
                        "text": para,
                        "type": "paragraph",
                        "position": i
                    })
            
            return {
                "text": text,
                "word_count": len(text.split()),
                "paragraphs": paragraphs,
                "headings": headings,
                "content_blocks": content_blocks,
                "language": self._detect_language(text),
                "structure": {
                    "type": "document",
                    "sections": len(headings),
                    "paragraphs": len(content_blocks)
                }
            }
            
        except UnicodeDecodeError:
            raise ProcessingError("Unable to decode text file. Please ensure it's in UTF-8 format.")
    
    async def _process_pdf(self, content: bytes, options: Dict[str, Any]) -> Dict[str, Any]:
        """Process PDF file"""
        try:
            pdf_reader = PyPDF2.PdfReader(io.BytesIO(content))
            
            text_content = ""
            pages = []
            
            for page_num, page in enumerate(pdf_reader.pages):
                page_text = page.extract_text()
                text_content += page_text + "\n"
                
                pages.append({
                    "page_number": page_num + 1,
                    "text": page_text,
                    "word_count": len(page_text.split()) if page_text else 0
                })
            
            # Basic structure detection
            lines = [line.strip() for line in text_content.split('\n') if line.strip()]
            
            return {
                "text": text_content,
                "page_count": len(pdf_reader.pages),
                "pages": pages,
                "word_count": len(text_content.split()),
                "language": self._detect_language(text_content),
                "structure": {
                    "type": "document",
                    "pages": len(pages),
                    "has_images": any(page.images for page in pdf_reader.pages if hasattr(page, 'images'))
                }
            }
            
        except Exception as e:
            raise ProcessingError(f"Failed to process PDF: {str(e)}")
    
    async def _process_docx(self, content: bytes, options: Dict[str, Any]) -> Dict[str, Any]:
        """Process DOCX file"""
        try:
            doc = Document(io.BytesIO(content))
            
            text_content = ""
            paragraphs = []
            headings = []
            
            for para in doc.paragraphs:
                if para.text.strip():
                    text_content += para.text + "\n"
                    
                    # Detect headings based on style
                    if para.style.name.startswith('Heading'):
                        level = int(para.style.name.split()[-1]) if para.style.name.split()[-1].isdigit() else 1
                        headings.append({
                            "text": para.text,
                            "level": level,
                            "style": para.style.name
                        })
                    else:
                        paragraphs.append({
                            "text": para.text,
                            "style": para.style.name
                        })
            
            return {
                "text": text_content,
                "word_count": len(text_content.split()),
                "paragraphs": paragraphs,
                "headings": headings,
                "language": self._detect_language(text_content),
                "structure": {
                    "type": "document",
                    "sections": len(headings),
                    "paragraphs": len(paragraphs),
                    "has_tables": len(doc.tables) > 0,
                    "has_images": len(doc.inline_shapes) > 0
                }
            }
            
        except Exception as e:
            raise ProcessingError(f"Failed to process DOCX: {str(e)}")
    
    async def _process_markdown(self, content: bytes, options: Dict[str, Any]) -> Dict[str, Any]:
        """Process Markdown file"""
        try:
            text = content.decode('utf-8')
            
            # Parse markdown to HTML
            md = markdown.Markdown(extensions=['toc', 'tables', 'fenced_code'])
            html = md.convert(text)
            
            # Extract structure
            lines = text.split('\n')
            headings = []
            content_blocks = []
            
            for line_num, line in enumerate(lines):
                line = line.strip()
                if line.startswith('#'):
                    level = len(line) - len(line.lstrip('#'))
                    heading_text = line.lstrip('#').strip()
                    headings.append({
                        "text": heading_text,
                        "level": level,
                        "line": line_num + 1
                    })
                elif line and not line.startswith('#'):
                    content_blocks.append({
                        "text": line,
                        "type": "paragraph",
                        "line": line_num + 1
                    })
            
            return {
                "text": text,
                "html": html,
                "word_count": len(text.split()),
                "headings": headings,
                "content_blocks": content_blocks,
                "language": self._detect_language(text),
                "structure": {
                    "type": "markdown",
                    "sections": len(headings),
                    "has_code_blocks": '```' in text,
                    "has_tables": '|' in text,
                    "has_links": '[' in text and '](' in text
                }
            }
            
        except UnicodeDecodeError:
            raise ProcessingError("Unable to decode markdown file. Please ensure it's in UTF-8 format.")
    
    async def _process_xmind(self, content: bytes, options: Dict[str, Any]) -> Dict[str, Any]:
        """Process XMind file"""
        try:
            # XMind files are ZIP archives containing XML
            import zipfile
            
            with zipfile.ZipFile(io.BytesIO(content)) as zf:
                # Read the main content file
                content_xml = zf.read('content.xml')
                root = ET.fromstring(content_xml)
                
                # Extract mind map structure
                topics = []
                central_topic = None
                
                def extract_topics(element, level=0, parent_id=None):
                    nonlocal central_topic
                    
                    for topic in element.findall('.//topic'):
                        topic_id = topic.get('id', str(uuid4()))
                        title_elem = topic.find('title')
                        title = title_elem.text if title_elem is not None else 'Untitled'
                        
                        topic_data = {
                            "id": topic_id,
                            "title": title,
                            "level": level,
                            "parent_id": parent_id,
                            "children": []
                        }
                        
                        if level == 0:
                            central_topic = topic_data
                        
                        topics.append(topic_data)
                        
                        # Recursively extract child topics
                        children = topic.findall('./topics/topic')
                        for child in children:
                            extract_topics(child, level + 1, topic_id)
                
                extract_topics(root)
                
                # Convert to hierarchical structure
                def build_hierarchy(topics_list):
                    topic_map = {t["id"]: t for t in topics_list}
                    
                    for topic in topics_list:
                        if topic["parent_id"] and topic["parent_id"] in topic_map:
                            topic_map[topic["parent_id"]]["children"].append(topic)
                    
                    return [t for t in topics_list if t["parent_id"] is None]
                
                hierarchy = build_hierarchy(topics)
                
                return {
                    "central_topic": central_topic["title"] if central_topic else "Mind Map",
                    "topics": topics,
                    "hierarchy": hierarchy,
                    "total_topics": len(topics),
                    "max_depth": max(t["level"] for t in topics) if topics else 0,
                    "structure": {
                        "type": "mindmap",
                        "format": "xmind",
                        "topics_count": len(topics)
                    }
                }
                
        except Exception as e:
            raise ProcessingError(f"Failed to process XMind file: {str(e)}")
    
    async def _process_image(self, content: bytes, options: Dict[str, Any]) -> Dict[str, Any]:
        """Process image file"""
        try:
            image = Image.open(io.BytesIO(content))
            
            # Basic image information
            return {
                "width": image.width,
                "height": image.height,
                "format": image.format,
                "mode": image.mode,
                "size_bytes": len(content),
                "has_text": False,  # Could integrate OCR here
                "structure": {
                    "type": "image",
                    "format": image.format.lower(),
                    "dimensions": f"{image.width}x{image.height}"
                }
            }
            
        except Exception as e:
            raise ProcessingError(f"Failed to process image: {str(e)}")
    
    async def _process_pptx(self, content: bytes, options: Dict[str, Any]) -> Dict[str, Any]:
        """Process PowerPoint file"""
        try:
            from pptx import Presentation
            
            prs = Presentation(io.BytesIO(content))
            
            slides_data = []
            text_content = ""
            
            for slide_num, slide in enumerate(prs.slides):
                slide_text = ""
                shapes_info = []
                
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text:
                        slide_text += shape.text + "\n"
                        shapes_info.append({
                            "type": "text",
                            "content": shape.text,
                            "shape_type": str(shape.shape_type)
                        })
                    elif shape.shape_type == 13:  # Picture
                        shapes_info.append({
                            "type": "image",
                            "shape_type": str(shape.shape_type)
                        })
                
                slides_data.append({
                    "slide_number": slide_num + 1,
                    "text": slide_text.strip(),
                    "shapes": shapes_info,
                    "layout": slide.slide_layout.name
                })
                
                text_content += slide_text
            
            return {
                "text": text_content,
                "slide_count": len(prs.slides),
                "slides": slides_data,
                "word_count": len(text_content.split()),
                "language": self._detect_language(text_content),
                "structure": {
                    "type": "presentation",
                    "slides": len(prs.slides),
                    "has_images": any(any(s["type"] == "image" for s in slide["shapes"]) for slide in slides_data),
                    "layouts_used": list(set(slide["layout"] for slide in slides_data))
                }
            }
            
        except Exception as e:
            raise ProcessingError(f"Failed to process PPTX: {str(e)}")
    
    def _detect_language(self, text: str) -> str:
        """Simple language detection based on common words"""
        # This is a simplified implementation
        # In production, you might want to use a proper language detection library
        
        english_indicators = ['the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'had', 'was', 'one', 'our', 'has']
        french_indicators = ['le', 'de', 'et', 'à', 'un', 'il', 'être', 'et', 'en', 'avoir', 'que', 'pour', 'dans', 'ce']
        spanish_indicators = ['el', 'la', 'de', 'que', 'y', 'a', 'en', 'un', 'es', 'se', 'no', 'te', 'lo', 'le']
        
        words = text.lower().split()
        
        english_count = sum(1 for word in words if word in english_indicators)
        french_count = sum(1 for word in words if word in french_indicators)
        spanish_count = sum(1 for word in words if word in spanish_indicators)
        
        if english_count > french_count and english_count > spanish_count:
            return 'en'
        elif french_count > spanish_count:
            return 'fr'
        elif spanish_count > 0:
            return 'es'
        else:
            return 'en'  # Default to English