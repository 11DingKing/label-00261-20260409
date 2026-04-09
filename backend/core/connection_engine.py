#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
连接引擎
管理模块之间的连接关系
"""

import logging
import uuid
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class Connection:
    """连接数据类"""
    source_id: str
    target_id: str
    source_port: str = "output"
    target_port: str = "input"
    id: str = field(default_factory=lambda: str(uuid.uuid4()))


class ConnectionEngine:
    """
    连接引擎
    管理模块间的连接关系，支持拓扑排序
    """
    
    def __init__(self):
        self._connections: Dict[str, Connection] = {}
        # 邻接表：source_id -> [target_ids]
        self._adjacency: Dict[str, List[str]] = {}
        # 反向邻接表：target_id -> [source_ids]
        self._reverse_adjacency: Dict[str, List[str]] = {}
    
    def add_connection(self, source_id: str, target_id: str,
                       source_port: str = "output", target_port: str = "input") -> Optional[Connection]:
        """
        添加连接
        
        Args:
            source_id: 源模块ID
            target_id: 目标模块ID
            source_port: 源端口
            target_port: 目标端口
            
        Returns:
            连接对象
        """
        # 检查是否会形成环
        if self._would_create_cycle(source_id, target_id):
            logger.warning(f"添加连接会形成环: {source_id} -> {target_id}")
            return None
        
        # 检查目标端口是否已被连接
        if self._is_input_connected(target_id, target_port):
            logger.warning(f"目标端口已被连接: {target_id}:{target_port}")
            return None
        
        connection = Connection(
            source_id=source_id,
            target_id=target_id,
            source_port=source_port,
            target_port=target_port
        )
        
        self._connections[connection.id] = connection
        
        # 更新邻接表
        if source_id not in self._adjacency:
            self._adjacency[source_id] = []
        self._adjacency[source_id].append(target_id)
        
        if target_id not in self._reverse_adjacency:
            self._reverse_adjacency[target_id] = []
        self._reverse_adjacency[target_id].append(source_id)
        
        logger.info(f"添加连接: {source_id} -> {target_id}")
        return connection
    
    def remove_connection(self, connection_id: str) -> bool:
        """
        移除连接
        
        Args:
            connection_id: 连接ID
            
        Returns:
            是否移除成功
        """
        if connection_id not in self._connections:
            return False
        
        conn = self._connections[connection_id]
        
        # 更新邻接表
        if conn.source_id in self._adjacency:
            self._adjacency[conn.source_id].remove(conn.target_id)
        if conn.target_id in self._reverse_adjacency:
            self._reverse_adjacency[conn.target_id].remove(conn.source_id)
        
        del self._connections[connection_id]
        logger.info(f"移除连接: {conn.source_id} -> {conn.target_id}")
        return True
    
    def remove_module_connections(self, module_id: str) -> int:
        """
        移除与指定模块相关的所有连接
        
        Args:
            module_id: 模块ID
            
        Returns:
            移除的连接数量
        """
        to_remove = []
        for conn_id, conn in self._connections.items():
            if conn.source_id == module_id or conn.target_id == module_id:
                to_remove.append(conn_id)
        
        for conn_id in to_remove:
            self.remove_connection(conn_id)
        
        return len(to_remove)
    
    def get_execution_order(self, module_ids: List[str]) -> List[str]:
        """
        获取执行顺序（拓扑排序）
        
        Args:
            module_ids: 所有模块ID列表
            
        Returns:
            排序后的模块ID列表
        """
        # 计算入度
        in_degree = {mid: 0 for mid in module_ids}
        for mid in module_ids:
            if mid in self._reverse_adjacency:
                in_degree[mid] = len([s for s in self._reverse_adjacency[mid] if s in module_ids])
        
        # 找到所有入度为0的节点（起始节点）
        queue = [mid for mid in module_ids if in_degree[mid] == 0]
        result = []
        
        while queue:
            # 按Y坐标排序（可选，保持视觉顺序）
            current = queue.pop(0)
            result.append(current)
            
            # 更新邻接节点的入度
            if current in self._adjacency:
                for neighbor in self._adjacency[current]:
                    if neighbor in in_degree:
                        in_degree[neighbor] -= 1
                        if in_degree[neighbor] == 0:
                            queue.append(neighbor)
        
        # 检查是否有环（未处理的节点）
        if len(result) != len(module_ids):
            logger.warning("检测到循环依赖，部分模块未被排序")
        
        return result
    
    def get_connections(self) -> List[Connection]:
        """获取所有连接"""
        return list(self._connections.values())
    
    def get_connection_by_id(self, connection_id: str) -> Optional[Connection]:
        """根据ID获取连接"""
        return self._connections.get(connection_id)
    
    def get_outgoing_connections(self, module_id: str) -> List[Connection]:
        """获取模块的所有输出连接"""
        return [c for c in self._connections.values() if c.source_id == module_id]
    
    def get_incoming_connections(self, module_id: str) -> List[Connection]:
        """获取模块的所有输入连接"""
        return [c for c in self._connections.values() if c.target_id == module_id]
    
    def _would_create_cycle(self, source_id: str, target_id: str) -> bool:
        """检查添加连接是否会形成环"""
        if source_id == target_id:
            return True
        
        # DFS 检查从 target 是否能到达 source
        visited = set()
        stack = [target_id]
        
        while stack:
            current = stack.pop()
            if current == source_id:
                return True
            if current in visited:
                continue
            visited.add(current)
            
            if current in self._adjacency:
                stack.extend(self._adjacency[current])
        
        return False
    
    def _is_input_connected(self, module_id: str, port: str) -> bool:
        """检查输入端口是否已被连接"""
        for conn in self._connections.values():
            if conn.target_id == module_id and conn.target_port == port:
                return True
        return False
    
    def clear(self):
        """清空所有连接"""
        self._connections.clear()
        self._adjacency.clear()
        self._reverse_adjacency.clear()
        logger.info("已清空所有连接")
    
    def to_dict(self) -> List[dict]:
        """序列化为字典列表"""
        return [
            {
                "id": c.id,
                "source": {"module_id": c.source_id, "port": c.source_port},
                "target": {"module_id": c.target_id, "port": c.target_port}
            }
            for c in self._connections.values()
        ]
    
    def from_dict(self, data: List[dict]):
        """从字典列表反序列化"""
        self.clear()
        for item in data:
            conn = Connection(
                id=item["id"],
                source_id=item["source"]["module_id"],
                target_id=item["target"]["module_id"],
                source_port=item["source"].get("port", "output"),
                target_port=item["target"].get("port", "input")
            )
            self._connections[conn.id] = conn
            
            if conn.source_id not in self._adjacency:
                self._adjacency[conn.source_id] = []
            self._adjacency[conn.source_id].append(conn.target_id)
            
            if conn.target_id not in self._reverse_adjacency:
                self._reverse_adjacency[conn.target_id] = []
            self._reverse_adjacency[conn.target_id].append(conn.source_id)
