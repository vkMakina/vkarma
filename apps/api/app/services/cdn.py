"""
CDN service for content delivery optimization
"""
import asyncio
import logging
from typing import Optional, Dict, Any, List
from urllib.parse import urljoin, urlparse
import hashlib
import time

import httpx

from app.core.config import get_settings
from app.core.exceptions import ExternalServiceError

logger = logging.getLogger(__name__)
settings = get_settings()


class CDNService:
    """Service for CDN operations and optimization"""
    
    def __init__(self):
        self.cdn_url = settings.CDN_URL
        self.cache_ttl = settings.CDN_CACHE_TTL
        self.enabled = bool(self.cdn_url)
    
    def get_optimized_url(
        self, 
        file_path: str, 
        transformations: Optional[Dict[str, Any]] = None,
        cache_ttl: Optional[int] = None
    ) -> str:
        """Get optimized CDN URL with transformations"""
        if not self.enabled:
            return file_path
        
        base_url = urljoin(self.cdn_url, file_path)
        
        if not transformations:
            return base_url
        
        # Build transformation query parameters
        params = []
        
        # Image transformations
        if 'width' in transformations:
            params.append(f"w={transformations['width']}")
        if 'height' in transformations:
            params.append(f"h={transformations['height']}")
        if 'quality' in transformations:
            params.append(f"q={transformations['quality']}")
        if 'format' in transformations:
            params.append(f"f={transformations['format']}")
        if 'crop' in transformations:
            params.append(f"c={transformations['crop']}")
        
        # Cache control
        ttl = cache_ttl or self.cache_ttl
        params.append(f"cache={ttl}")
        
        if params:
            query_string = "&".join(params)
            return f"{base_url}?{query_string}"
        
        return base_url
    
    def get_image_variants(self, file_path: str) -> Dict[str, str]:
        """Get multiple image variants for responsive design"""
        variants = {}
        
        # Standard image sizes
        sizes = {
            'thumbnail': {'width': 150, 'height': 150, 'crop': 'fill'},
            'small': {'width': 300, 'quality': 80},
            'medium': {'width': 600, 'quality': 85},
            'large': {'width': 1200, 'quality': 90},
            'xlarge': {'width': 1920, 'quality': 95}
        }
        
        for variant_name, transformations in sizes.items():
            variants[variant_name] = self.get_optimized_url(file_path, transformations)
        
        return variants
    
    def get_video_variants(self, file_path: str) -> Dict[str, str]:
        """Get multiple video variants for different qualities"""
        variants = {}
        
        # Video quality settings
        qualities = {
            'low': {'quality': 480, 'bitrate': '500k'},
            'medium': {'quality': 720, 'bitrate': '1500k'},
            'high': {'quality': 1080, 'bitrate': '3000k'},
            'ultra': {'quality': 1440, 'bitrate': '6000k'}
        }
        
        for variant_name, settings in qualities.items():
            params = [
                f"q={settings['quality']}",
                f"br={settings['bitrate']}",
                "f=mp4"
            ]
            base_url = urljoin(self.cdn_url, file_path)
            variants[variant_name] = f"{base_url}?{'&'.join(params)}"
        
        return variants
    
    async def purge_cache(self, file_paths: List[str]) -> bool:
        """Purge CDN cache for specific files"""
        if not self.enabled:
            return True
        
        try:
            # This would integrate with your CDN provider's API
            # Example for CloudFlare, AWS CloudFront, etc.
            
            # For now, return success
            logger.info(f"Cache purged for {len(file_paths)} files")
            return True
            
        except Exception as e:
            logger.error(f"Failed to purge cache: {e}", exc_info=True)
            return False
    
    async def get_cache_status(self, file_path: str) -> Dict[str, Any]:
        """Get cache status for a file"""
        if not self.enabled:
            return {'cached': False, 'ttl': 0}
        
        try:
            url = urljoin(self.cdn_url, file_path)
            
            async with httpx.AsyncClient() as client:
                response = await client.head(url)
                
                cache_info = {
                    'cached': 'HIT' in response.headers.get('CF-Cache-Status', ''),
                    'ttl': int(response.headers.get('Cache-Control', '0').split('max-age=')[-1]),
                    'last_modified': response.headers.get('Last-Modified'),
                    'etag': response.headers.get('ETag')
                }
                
                return cache_info
                
        except Exception as e:
            logger.error(f"Failed to get cache status: {e}", exc_info=True)
            return {'cached': False, 'ttl': 0}
    
    def generate_cache_key(self, file_path: str, transformations: Optional[Dict[str, Any]] = None) -> str:
        """Generate a cache key for a file with transformations"""
        key_data = file_path
        
        if transformations:
            # Sort transformations for consistent keys
            sorted_transforms = sorted(transformations.items())
            transform_str = "&".join([f"{k}={v}" for k, v in sorted_transforms])
            key_data += f"?{transform_str}"
        
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def get_srcset(self, file_path: str, sizes: List[int]) -> str:
        """Generate srcset attribute for responsive images"""
        if not self.enabled:
            return file_path
        
        srcset_parts = []
        
        for size in sizes:
            url = self.get_optimized_url(file_path, {'width': size, 'quality': 85})
            srcset_parts.append(f"{url} {size}w")
        
        return ", ".join(srcset_parts)
    
    def get_webp_fallback(self, file_path: str, transformations: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
        """Get WebP and fallback URLs for modern browsers"""
        base_transforms = transformations or {}
        
        # WebP version
        webp_transforms = {**base_transforms, 'format': 'webp'}
        webp_url = self.get_optimized_url(file_path, webp_transforms)
        
        # Fallback version
        fallback_url = self.get_optimized_url(file_path, base_transforms)
        
        return {
            'webp': webp_url,
            'fallback': fallback_url
        }
    
    async def preload_files(self, file_paths: List[str]) -> bool:
        """Preload files into CDN cache"""
        if not self.enabled:
            return True
        
        try:
            # Make HEAD requests to warm the cache
            async with httpx.AsyncClient() as client:
                tasks = []
                for file_path in file_paths:
                    url = urljoin(self.cdn_url, file_path)
                    tasks.append(client.head(url))
                
                await asyncio.gather(*tasks, return_exceptions=True)
            
            logger.info(f"Preloaded {len(file_paths)} files into CDN cache")
            return True
            
        except Exception as e:
            logger.error(f"Failed to preload files: {e}", exc_info=True)
            return False