import mgclient
import logging
import os

logger = logging.getLogger(__name__)

class MemgraphClient:
    def __init__(self):
        self.host = os.environ.get("MEMGRAPH_HOST", "127.0.0.1")
        self.port = int(os.environ.get("MEMGRAPH_PORT", 7687))
        self.username = os.environ.get("MEMGRAPH_USER", "")
        self.password = os.environ.get("MEMGRAPH_PW", "")
        
    def get_connection(self):
        """Create and return a connection to Memgraph"""
        try:
            conn = mgclient.connect(
                host=self.host,
                port=self.port,
                username=self.username,
                password=self.password
            )
            return conn
        except Exception as e:
            logger.error(f"Failed to connect to Memgraph: {e}")
            raise
    
    def get_all_nodes_and_edges(self):
        """Fetch all nodes and edges from the graph"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            # Get all nodes
            cursor.execute("MATCH (n) RETURN n")
            nodes_result = cursor.fetchall()
            
            # Get all edges with their nodes
            cursor.execute("""
                MATCH (a)-[r]->(b) 
                RETURN a, r, b, type(r) as edge_type
            """)
            edges_result = cursor.fetchall()
            
            return self._process_graph_data(nodes_result, edges_result)
            
        except Exception as e:
            logger.error(f"Error fetching graph data: {e}")
            raise
        finally:
            conn.close()
    
    def _process_graph_data(self, nodes_result, edges_result):
        """Process raw Memgraph data into visualization format"""
        nodes = {}
        edges = []
        
        # Process nodes
        for (node,) in nodes_result:
            node_id = str(node.id)
            labels = list(node.labels) if node.labels else ['Node']
            label = labels[0]  # Use first label as primary
            
            # Get node name from properties
            name = node.properties.get('name', 
                   node.properties.get('title',
                   node.properties.get('id', f"{label}_{node_id}")))
            
            nodes[node_id] = {
                'id': node_id,
                'label': label,
                'name': str(name),
                'properties': dict(node.properties),
                'labels': labels
            }
        
        # Process edges
        for source_node, edge, target_node, edge_type in edges_result:
            source_id = str(source_node.id)
            target_id = str(target_node.id)
            
            # Ensure nodes exist in nodes dict
            if source_id not in nodes:
                nodes[source_id] = self._create_node_from_memgraph_node(source_node)
            if target_id not in nodes:
                nodes[target_id] = self._create_node_from_memgraph_node(target_node)
            
            # Get edge name from properties or use type
            edge_name = edge.properties.get('name', 
                       edge.properties.get('type', edge_type))
            
            edges.append({
                'source': source_id,
                'target': target_id,
                'type': edge_type,
                'name': str(edge_name),
                'properties': dict(edge.properties)
            })
        
        return {
            'nodes': list(nodes.values()),
            'edges': edges
        }
    
    def _create_node_from_memgraph_node(self, node):
        """Helper to create node dict from Memgraph node object"""
        node_id = str(node.id)
        labels = list(node.labels) if node.labels else ['Node']
        label = labels[0]
        
        name = node.properties.get('name', 
               node.properties.get('title',
               node.properties.get('id', f"{label}_{node_id}")))
        
        return {
            'id': node_id,
            'label': label,
            'name': str(name),
            'properties': dict(node.properties),
            'labels': labels
        }