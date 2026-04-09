#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
.coa 文件处理模块
COA = Computer Operation Automation

文件格式说明:
- 版本 1.x: 纯 JSON 格式（向后兼容）
- 版本 2.x: 二进制格式（gzip 压缩 + 校验和）

文件结构 (v2.x):
┌─────────────────────────────────────┐
│ Magic Number (4 bytes): "COA\x00"   │
│ Version (2 bytes): major.minor      │
│ Flags (2 bytes): 压缩/加密标志       │
│ Checksum (32 bytes): SHA-256        │
│ Data Length (4 bytes): uint32       │
│ Data: gzip 压缩的 JSON              │
└─────────────────────────────────────┘
"""

import json
import gzip
import struct
import hashlib
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


class COAHandler:
    """
    .coa 文件处理器
    负责项目的序列化和反序列化
    支持 v1 (JSON) 和 v2 (二进制) 格式
    """
    
    FORMAT_NAME = "COA"
    FORMAT_VERSION = "2.0.0"
    FILE_EXTENSION = ".coa"
    
    # 二进制格式常量
    MAGIC_NUMBER = b"COA\x00"
    VERSION_MAJOR = 2
    VERSION_MINOR = 0
    
    # 标志位
    FLAG_COMPRESSED = 0x01
    FLAG_ENCRYPTED = 0x02  # 预留
    
    @classmethod
    def create_empty_project(cls, name: str = "未命名项目") -> dict:
        """
        创建空项目结构
        
        Args:
            name: 项目名称
            
        Returns:
            项目数据字典
        """
        return {
            "format": cls.FORMAT_NAME,
            "version": cls.FORMAT_VERSION,
            "metadata": {
                "name": name,
                "author": "",
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "description": ""
            },
            "modules": [],
            "connections": [],
            "variables": {}
        }
    
    @classmethod
    def _compute_checksum(cls, data: bytes) -> bytes:
        """计算数据校验和 (SHA-256)"""
        return hashlib.sha256(data).digest()
    
    @classmethod
    def _compress_data(cls, data: bytes) -> bytes:
        """压缩数据"""
        return gzip.compress(data, compresslevel=6)
    
    @classmethod
    def _decompress_data(cls, data: bytes) -> bytes:
        """解压数据"""
        return gzip.decompress(data)
    
    @classmethod
    def save(cls, filepath: str, project_data: dict, use_binary: bool = True) -> bool:
        """
        保存项目到 .coa 文件
        
        Args:
            filepath: 文件路径
            project_data: 项目数据
            use_binary: 是否使用二进制格式 (v2)
            
        Returns:
            是否保存成功
        """
        try:
            # 确保文件扩展名正确
            path = Path(filepath)
            if path.suffix.lower() != cls.FILE_EXTENSION:
                path = path.with_suffix(cls.FILE_EXTENSION)
            
            # 更新时间戳和版本
            project_data["metadata"]["updated_at"] = datetime.now().isoformat()
            project_data["version"] = cls.FORMAT_VERSION
            
            if use_binary:
                cls._save_binary(path, project_data)
            else:
                cls._save_json(path, project_data)
            
            logger.info(f"项目已保存: {path}")
            return True
            
        except Exception as e:
            logger.error(f"保存项目失败: {e}")
            return False
    
    @classmethod
    def _save_json(cls, path: Path, project_data: dict):
        """保存为 JSON 格式 (v1 兼容)"""
        project_data["version"] = "1.0.0"
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(project_data, f, ensure_ascii=False, indent=2)
    
    @classmethod
    def _save_binary(cls, path: Path, project_data: dict):
        """保存为二进制格式 (v2)"""
        # 序列化 JSON
        json_data = json.dumps(project_data, ensure_ascii=False).encode('utf-8')
        
        # 压缩
        compressed_data = cls._compress_data(json_data)
        
        # 计算校验和
        checksum = cls._compute_checksum(compressed_data)
        
        # 构建文件头
        flags = cls.FLAG_COMPRESSED
        header = struct.pack(
            '<4sBBH32sI',  # little-endian
            cls.MAGIC_NUMBER,
            cls.VERSION_MAJOR,
            cls.VERSION_MINOR,
            flags,
            checksum,
            len(compressed_data)
        )
        
        # 写入文件
        with open(path, 'wb') as f:
            f.write(header)
            f.write(compressed_data)
    
    @classmethod
    def load(cls, filepath: str) -> Optional[dict]:
        """
        从 .coa 文件加载项目
        自动检测文件格式 (v1 JSON 或 v2 二进制)
        
        Args:
            filepath: 文件路径
            
        Returns:
            项目数据字典，失败返回 None
        """
        try:
            path = Path(filepath)
            
            if not path.exists():
                logger.error(f"文件不存在: {path}")
                return None
            
            # 读取文件头判断格式
            with open(path, 'rb') as f:
                magic = f.read(4)
            
            if magic == cls.MAGIC_NUMBER:
                data = cls._load_binary(path)
            else:
                data = cls._load_json(path)
            
            if data is None:
                return None
            
            # 验证文件格式
            if not cls.validate(data):
                logger.error("文件格式无效")
                return None
            
            logger.info(f"项目已加载: {path}")
            return data
            
        except Exception as e:
            logger.error(f"加载项目失败: {e}")
            return None
    
    @classmethod
    def _load_json(cls, path: Path) -> Optional[dict]:
        """加载 JSON 格式 (v1)"""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except json.JSONDecodeError as e:
            logger.error(f"JSON 解析错误: {e}")
            return None
    
    @classmethod
    def _load_binary(cls, path: Path) -> Optional[dict]:
        """加载二进制格式 (v2)"""
        try:
            with open(path, 'rb') as f:
                # 读取文件头
                header_data = f.read(44)  # 4 + 1 + 1 + 2 + 32 + 4 = 44 bytes
                
                magic, major, minor, flags, checksum, data_len = struct.unpack(
                    '<4sBBH32sI', header_data
                )
                
                # 验证魔数
                if magic != cls.MAGIC_NUMBER:
                    logger.error("无效的文件魔数")
                    return None
                
                # 读取数据
                compressed_data = f.read(data_len)
                
                # 验证校验和
                computed_checksum = cls._compute_checksum(compressed_data)
                if computed_checksum != checksum:
                    logger.error("文件校验和不匹配，文件可能已损坏")
                    return None
                
                # 解压
                if flags & cls.FLAG_COMPRESSED:
                    json_data = cls._decompress_data(compressed_data)
                else:
                    json_data = compressed_data
                
                # 解析 JSON
                return json.loads(json_data.decode('utf-8'))
                
        except struct.error as e:
            logger.error(f"文件头解析错误: {e}")
            return None
        except gzip.BadGzipFile as e:
            logger.error(f"解压缩错误: {e}")
            return None
    
    @classmethod
    def validate(cls, data: dict) -> bool:
        """
        验证项目数据格式
        
        Args:
            data: 项目数据
            
        Returns:
            是否有效
        """
        required_keys = ["format", "version", "metadata"]
        
        # 检查必需字段
        for key in required_keys:
            if key not in data:
                logger.warning(f"缺少必需字段: {key}")
                return False
        
        # 检查格式标识
        if data.get("format") != cls.FORMAT_NAME:
            logger.warning(f"格式标识不匹配: {data.get('format')}")
            return False
        
        return True
    
    @classmethod
    def get_file_info(cls, filepath: str) -> Optional[dict]:
        """
        获取文件信息（不完全加载）
        
        Args:
            filepath: 文件路径
            
        Returns:
            文件信息字典
        """
        try:
            path = Path(filepath)
            if not path.exists():
                return None
            
            info = {
                "path": str(path),
                "size": path.stat().st_size,
                "modified": datetime.fromtimestamp(path.stat().st_mtime).isoformat()
            }
            
            # 读取文件头判断格式
            with open(path, 'rb') as f:
                magic = f.read(4)
            
            if magic == cls.MAGIC_NUMBER:
                info["format_version"] = "2.x (binary)"
                info["compressed"] = True
            else:
                info["format_version"] = "1.x (JSON)"
                info["compressed"] = False
            
            return info
            
        except Exception as e:
            logger.error(f"获取文件信息失败: {e}")
            return None
    
    @classmethod
    def serialize_module(cls, module: Any) -> dict:
        """
        序列化单个模块
        
        Args:
            module: 模块对象
            
        Returns:
            模块数据字典
        """
        return {
            "id": module.id,
            "type": module.module_type,
            "name": module.name,
            "position": {
                "x": module.x,
                "y": module.y
            },
            "parameters": module.parameters.copy()
        }
    
    @classmethod
    def serialize_connection(cls, connection: Any) -> dict:
        """
        序列化单个连接
        
        Args:
            connection: 连接对象
            
        Returns:
            连接数据字典
        """
        return {
            "id": connection.id,
            "source": {
                "module_id": connection.source_id,
                "port": connection.source_port
            },
            "target": {
                "module_id": connection.target_id,
                "port": connection.target_port
            }
        }
