import re
from typing import List, Tuple, Optional

class CypherQueryValidator:
    """
    Validates that Cypher queries are read-only and don't modify the knowledge graph.
    """
    
    # Keywords that indicate write operations
    WRITE_KEYWORDS = {
        'CREATE', 'MERGE', 'SET', 'DELETE', 'REMOVE', 'DROP', 
        'DETACH DELETE', 'FOREACH', 'CALL', 'LOAD CSV'
    }
    
    # Keywords that indicate read operations (allowed)
    READ_KEYWORDS = {
        'MATCH', 'RETURN', 'WHERE', 'WITH', 'UNWIND', 'ORDER BY',
        'LIMIT', 'SKIP', 'UNION', 'OPTIONAL MATCH', 'COUNT', 'COLLECT',
        'DISTINCT', 'AS', 'AND', 'OR', 'NOT', 'XOR', 'IN', 'STARTS WITH',
        'ENDS WITH', 'CONTAINS', 'EXISTS', 'CASE', 'WHEN', 'THEN', 'ELSE', 'END'
    }
    
    def __init__(self):
        # Compile regex patterns for efficiency
        self.write_pattern = self._compile_write_pattern()
        self.comment_pattern = re.compile(r'//.*?$|/\*.*?\*/', re.MULTILINE | re.DOTALL)
        self.string_pattern = re.compile(r'"([^"\\]|\\.)*"|\'([^\'\\]|\\.)*\'')
    
    def _compile_write_pattern(self) -> re.Pattern:
        """Compile regex pattern to detect write operations."""
        # Create pattern that matches write keywords as whole words
        keywords = '|'.join(re.escape(keyword) for keyword in self.WRITE_KEYWORDS)
        return re.compile(rf'\b({keywords})\b', re.IGNORECASE)
    
    def _remove_comments_and_strings(self, query: str) -> str:
        """Remove comments and string literals to avoid false positives."""
        # Remove comments
        query = self.comment_pattern.sub('', query)
        # Replace string literals with placeholders
        query = self.string_pattern.sub('""', query)
        return query
    
    def _normalize_query(self, query: str) -> str:
        """Normalize the query by removing extra whitespace and converting to uppercase."""
        # Remove comments and strings first
        query = self._remove_comments_and_strings(query)
        # Normalize whitespace
        query = ' '.join(query.split())
        return query.upper()
    
    def validate_query(self, query: str) -> Tuple[bool, List[str]]:
        """
        Validate that a Cypher query is read-only.
        
        Args:
            query: The Cypher query string to validate
            
        Returns:
            Tuple of (is_valid, violations) where:
            - is_valid: True if query is read-only, False otherwise
            - violations: List of detected write operations
        """
        if not query or not query.strip():
            return True, []
        
        # Normalize the query
        normalized_query = self._normalize_query(query)
        
        # Find all write operations
        violations = []
        matches = self.write_pattern.finditer(normalized_query)
        
        for match in matches:
            violations.append(match.group(1))
        
        # Additional specific checks
        violations.extend(self._check_specific_patterns(normalized_query))
        
        # Remove duplicates while preserving order
        violations = list(dict.fromkeys(violations))
        
        return len(violations) == 0, violations
    
    def _check_specific_patterns(self, query: str) -> List[str]:
        """Check for specific patterns that might indicate write operations."""
        violations = []
        
        # Check for procedure calls that might modify data
        if re.search(r'\bCALL\s+\w+', query, re.IGNORECASE):
            violations.append('CALL (procedure calls can modify data)')
        
        # Check for LOAD CSV which can be used with write operations
        if re.search(r'\bLOAD\s+CSV', query, re.IGNORECASE):
            violations.append('LOAD CSV (often used with write operations)')
        
        # Check for FOREACH which can contain write operations
        if re.search(r'\bFOREACH', query, re.IGNORECASE):
            violations.append('FOREACH (can contain write operations)')
        
        return violations
    
    def is_read_only(self, query: str) -> bool:
        """
        Simple boolean check if query is read-only.
        
        Args:
            query: The Cypher query string to validate
            
        Returns:
            True if query is read-only, False otherwise
        """
        is_valid, _ = self.validate_query(query)
        return is_valid
    
    def get_violation_details(self, query: str) -> dict:
        """
        Get detailed information about query violations.
        
        Args:
            query: The Cypher query string to validate
            
        Returns:
            Dictionary with validation results and details
        """
        is_valid, violations = self.validate_query(query)
        
        return {
            'is_read_only': is_valid,
            'violations': violations,
            'violation_count': len(violations),
            'query_length': len(query),
            'normalized_query': self._normalize_query(query) if violations else None
        }


# Example usage and test function
def test_cypher_validator():
    """Test the validator with various query examples."""
    validator = CypherQueryValidator()
    
    # Test cases
    test_queries = [
        # Valid read-only queries
        ("MATCH (n) RETURN n", True),
        ("MATCH (p:Person) WHERE p.age > 25 RETURN p.name", True),
        ("MATCH (a)-[:KNOWS]->(b) RETURN a, b LIMIT 10", True),
        ("MATCH (n) WITH n ORDER BY n.created DESC RETURN n", True),
        
        # Invalid queries with write operations
        ("CREATE (n:Person {name: 'John'})", False),
        ("MATCH (n) SET n.updated = timestamp()", False),
        ("MATCH (n:Person) DELETE n", False),
        ("MERGE (n:Person {name: 'Jane'})", False),
        ("MATCH (n) REMOVE n.property", False),
        
        # Edge cases
        ("MATCH (n) RETURN n // CREATE comment", True),  # Comment should be ignored
        ("MATCH (n) WHERE n.name = 'CREATE' RETURN n", True),  # String literal
        ("", True),  # Empty query
        ("   ", True),  # Whitespace only
    ]
    
    print("Testing Cypher Query Validator:")
    print("=" * 50)
    
    for query, expected in test_queries:
        is_valid, violations = validator.validate_query(query)
        status = "✓" if is_valid == expected else "✗"
        
        print(f"{status} Query: {query[:50]}{'...' if len(query) > 50 else ''}")
        print(f"   Expected: {'Read-only' if expected else 'Write operation'}")
        print(f"   Result: {'Read-only' if is_valid else 'Write operation'}")
        if violations:
            print(f"   Violations: {', '.join(violations)}")
        print()


if __name__ == "__main__":
    test_cypher_validator()