import requests
import json
import time
from typing import List, Dict

API_URL = "http://localhost:8000"

test_scenarios = [
    {
        "name": "Simple Movie Query",
        "query": "What movies did Christopher Nolan direct?",
        "expected_tools": ["graph_query"],
        "expected_entities": ["Christopher Nolan", "Inception", "The Dark Knight", "Interstellar"]
    },
    {
        "name": "Actor Relationship Query",
        "query": "Who acted in The Godfather?",
        "expected_tools": ["graph_query"],
        "expected_entities": ["Al Pacino", "Marlon Brando"]
    },
    {
        "name": "Movie Recommendation",
        "query": "Recommend me Drama movies with rating above 9.0",
        "expected_tools": ["movie_recommendation"],
        "expected_entities": ["Drama", "rating"]
    },
    {
        "name": "Complex Graph Traversal",
        "query": "What movies have actors who also worked with Christopher Nolan?",
        "expected_tools": ["graph_query"],
        "expected_entities": ["Christopher Nolan", "collaborated"]
    },
    {
        "name": "Hybrid Query with External Search",
        "query": "What awards did The Shawshank Redemption win?",
        "expected_tools": ["web_search", "graph_query"],
        "expected_entities": ["The Shawshank Redemption", "awards"]
    }
]

class TestResult:
    def __init__(self, name: str, passed: bool, response_time: float, details: str):
        self.name = name
        self.passed = passed
        self.response_time = response_time
        self.details = details

def run_test_scenario(scenario: Dict) -> TestResult:
    print(f"\n{'='*60}")
    print(f"Running: {scenario['name']}")
    print(f"Query: {scenario['query']}")
    print(f"{'='*60}")
    
    start_time = time.time()
    
    try:
        response = requests.post(
            f"{API_URL}/ask",
            json={"query": scenario['query']},
            timeout=30
        )
        
        response_time = time.time() - start_time
        
        if response.status_code != 200:
            return TestResult(
                scenario['name'],
                False,
                response_time,
                f"HTTP Error: {response.status_code}"
            )
        
        data = response.json()
        
        print(f"\n✓ Response received in {response_time:.2f}s")
        print(f"✓ Steps taken: {data['steps']}")
        print(f"✓ Tools used: {len(data['tool_calls'])}")
        
        for tool_call in data['tool_calls']:
            print(f"  - {tool_call['tool']}")
        
        print(f"\nAnswer Preview:")
        print(data['answer'][:200] + "..." if len(data['answer']) > 200 else data['answer'])
        
        checks_passed = 0
        total_checks = 0
        
        if 'expected_tools' in scenario:
            total_checks += 1
            tools_used = [tc['tool'] for tc in data['tool_calls']]
            if any(tool in tools_used for tool in scenario['expected_tools']):
                checks_passed += 1
                print(f"\n✓ Expected tools were used")
            else:
                print(f"\n✗ Expected tools not found. Got: {tools_used}")
        
        if 'expected_entities' in scenario:
            total_checks += 1
            answer_lower = data['answer'].lower()
            entities_found = sum(1 for entity in scenario['expected_entities'] 
                               if entity.lower() in answer_lower)
            if entities_found > 0:
                checks_passed += 1
                print(f"✓ Found {entities_found}/{len(scenario['expected_entities'])} expected entities")
            else:
                print(f"✗ No expected entities found in answer")
        
        passed = checks_passed >= total_checks * 0.5 if total_checks > 0 else True
        
        return TestResult(
            scenario['name'],
            passed,
            response_time,
            f"Checks passed: {checks_passed}/{total_checks}"
        )
        
    except requests.exceptions.Timeout:
        response_time = time.time() - start_time
        return TestResult(
            scenario['name'],
            False,
            response_time,
            "Request timed out"
        )
    except Exception as e:
        response_time = time.time() - start_time
        return TestResult(
            scenario['name'],
            False,
            response_time,
            f"Error: {str(e)}"
        )

def run_all_tests():
    print("\n" + "="*60)
    print("AGENTIC AI SYSTEM - TEST SUITE")
    print("="*60)
    
    try:
        health_response = requests.get(f"{API_URL}/health", timeout=5)
        if health_response.status_code != 200:
            print("\n✗ API health check failed. Make sure the backend is running.")
            return
        print("✓ API health check passed")
    except:
        print("\n✗ Cannot connect to API. Make sure the backend is running at", API_URL)
        return
    
    results: List[TestResult] = []
    
    for scenario in test_scenarios:
        result = run_test_scenario(scenario)
        results.append(result)
        time.sleep(1)
    
    print("\n" + "="*60)
    print("TEST RESULTS SUMMARY")
    print("="*60)
    
    passed_count = sum(1 for r in results if r.passed)
    total_count = len(results)
    
    for result in results:
        status = "✓ PASS" if result.passed else "✗ FAIL"
        print(f"{status} | {result.name}")
        print(f"      Time: {result.response_time:.2f}s | {result.details}")
    
    print(f"\n{'='*60}")
    print(f"Overall: {passed_count}/{total_count} tests passed ({passed_count/total_count*100:.1f}%)")
    print(f"Average response time: {sum(r.response_time for r in results)/len(results):.2f}s")
    print(f"{'='*60}\n")

if __name__ == "__main__":
    run_all_tests()
