#!/usr/bin/env python3
"""
AI Study Buddy - Test Script
Simple test to verify the application works correctly
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from ai_integration import AIQuestionGenerator

def test_ai_integration():
    """Test the AI integration module"""
    print("🧪 Testing AI Integration...")
    
    generator = AIQuestionGenerator()
    
    sample_text = """
    Photosynthesis is the process by which plants convert light energy into chemical energy. 
    This process occurs in the chloroplasts of plant cells and involves two main stages: 
    the light-dependent reactions and the Calvin cycle. In the light-dependent reactions, 
    chlorophyll absorbs light energy and converts it into chemical energy in the form of ATP and NADPH.
    The Calvin cycle uses this energy to convert carbon dioxide into glucose.
    """
    
    try:
        questions = generator.generate_questions_from_text(sample_text, 5)
        
        print(f"✅ Generated {len(questions)} questions successfully")
        
        for i, q in enumerate(questions, 1):
            print(f"\n{i}. {q['question']}")
            print(f"   Answer: {q['answer'][:100]}...")
        
        return True
        
    except Exception as e:
        print(f"❌ AI integration test failed: {e}")
        return False

def test_flask_imports():
    """Test Flask application imports"""
    print("\n🧪 Testing Flask Application...")
    
    try:
        from app import app
        print("✅ Flask app imported successfully")
        
        # Test app configuration
        with app.test_client() as client:
            response = client.get('/')
            print(f"✅ Root route responds with status: {response.status_code}")
        
        return True
        
    except Exception as e:
        print(f"❌ Flask app test failed: {e}")
        return False

def test_dependencies():
    """Test required dependencies"""
    print("\n🧪 Testing Dependencies...")
    
    dependencies = [
        'flask',
        'requests',
        'transformers',
        'torch'
    ]
    
    failed_imports = []
    
    for dep in dependencies:
        try:
            __import__(dep)
            print(f"✅ {dep}")
        except ImportError:
            print(f"❌ {dep}")
            failed_imports.append(dep)
    
    if failed_imports:
        print(f"\n⚠️ Missing dependencies: {', '.join(failed_imports)}")
        print("   Run: pip install -r requirements.txt")
        return False
    
    return True

def main():
    """Run all tests"""
    print("=" * 60)
    print("🧠 AI Study Buddy - Test Suite")
    print("=" * 60)
    
    tests = [
        ("Dependencies", test_dependencies),
        ("Flask App", test_flask_imports),
        ("AI Integration", test_ai_integration)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 Test Results Summary")
    print("=" * 60)
    
    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{test_name:20} {status}")
        if result:
            passed += 1
    
    print(f"\nPassed: {passed}/{len(results)} tests")
    
    if passed == len(results):
        print("\n🎉 All tests passed! Your Study Buddy is ready to go!")
        print("\nNext steps:")
        print("1. Run: python app.py")
        print("2. Open: http://localhost:5000")
        print("3. Start studying!")
    else:
        print(f"\n⚠️ {len(results) - passed} test(s) failed. Please check the errors above.")
    
    return passed == len(results)

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)




