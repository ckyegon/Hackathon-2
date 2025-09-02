"""
AI Integration Module for Study Buddy
Handles Hugging Face API integration for generating quiz questions
"""

import requests
import os
import json
import re
from typing import List, Dict, Optional

class AIQuestionGenerator:
    def __init__(self, api_key: str = None):
        """
        Initialize the AI Question Generator
        
        Args:
            api_key: Hugging Face API key (if None, will use environment variable)
        """
        self.api_key = api_key or os.getenv('HUGGING_FACE_API_KEY')
        self.base_url = "https://api-inference.huggingface.co/models"
        
        # Different models for different types of question generation
        self.models = {
            'question_generation': 'microsoft/DialoGPT-medium',
            'text_generation': 'gpt2',
            'summarization': 'facebook/bart-large-cnn',
            'question_answering': 'distilbert-base-cased-distilled-squad'
        }
    
    def generate_questions_from_text(self, study_notes: str, num_questions: int = 5) -> List[Dict[str, str]]:
        """
        Generate quiz questions from study notes using AI
        
        Args:
            study_notes: The text content to generate questions from
            num_questions: Number of questions to generate
            
        Returns:
            List of dictionaries containing 'question' and 'answer' keys
        """
        try:
            # First, try to use Hugging Face API if available
            if self.api_key and self.api_key != 'your-api-key-here':
                return self._generate_with_hugging_face(study_notes, num_questions)
            else:
                # Fallback to rule-based generation
                return self._generate_with_rules(study_notes, num_questions)
                
        except Exception as e:
            print(f"Error generating questions: {e}")
            # Return fallback questions
            return self._generate_fallback_questions(study_notes, num_questions)
    
    def _generate_with_hugging_face(self, study_notes: str, num_questions: int) -> List[Dict[str, str]]:
        """
        Generate questions using Hugging Face API
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        # Prepare the prompt for question generation
        prompt = f"""
        Based on the following study material, generate {num_questions} quiz questions with answers.
        
        Study Material:
        {study_notes[:1000]}  # Limit to avoid token limits
        
        Please format your response as JSON with this structure:
        [
            {{"question": "Question text", "answer": "Answer text"}},
            {{"question": "Question text", "answer": "Answer text"}}
        ]
        """
        
        payload = {
            "inputs": prompt,
            "parameters": {
                "max_length": 1000,
                "temperature": 0.7,
                "do_sample": True,
                "top_p": 0.9
            }
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/{self.models['text_generation']}",
                headers=headers,
                json=payload,
                timeout=30
            )
            response.raise_for_status()
            
            result = response.json()
            generated_text = result[0].get('generated_text', '')
            
            # Try to parse JSON from the generated text
            return self._parse_generated_questions(generated_text, num_questions)
            
        except requests.exceptions.RequestException as e:
            print(f"Hugging Face API error: {e}")
            return self._generate_with_rules(study_notes, num_questions)
    
    def _parse_generated_questions(self, generated_text: str, num_questions: int) -> List[Dict[str, str]]:
        """
        Parse questions from AI-generated text
        """
        try:
            # Try to extract JSON from the generated text
            json_match = re.search(r'\[.*\]', generated_text, re.DOTALL)
            if json_match:
                questions_data = json.loads(json_match.group())
                if isinstance(questions_data, list):
                    return questions_data[:num_questions]
        except (json.JSONDecodeError, AttributeError):
            pass
        
        # If JSON parsing fails, try to extract questions manually
        return self._extract_questions_from_text(generated_text, num_questions)
    
    def _extract_questions_from_text(self, text: str, num_questions: int) -> List[Dict[str, str]]:
        """
        Extract questions and answers from unstructured text
        """
        questions = []
        
        # Look for question patterns
        question_patterns = [
            r'Q\d*[:\-\s]*(.*?)(?=A\d*[:\-\s]*|$)',
            r'Question\s*\d*[:\-\s]*(.*?)(?=Answer\s*\d*[:\-\s]*|$)',
            r'What.*?\?',
            r'How.*?\?',
            r'Why.*?\?',
            r'When.*?\?',
            r'Where.*?\?'
        ]
        
        for pattern in question_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE | re.DOTALL)
            for match in matches[:num_questions]:
                if len(match.strip()) > 10:  # Ensure it's a substantial question
                    questions.append({
                        'question': match.strip(),
                        'answer': 'Answer extracted from the study material.'
                    })
        
        return questions[:num_questions] if questions else self._generate_fallback_questions(text, num_questions)
    
    def _generate_with_rules(self, study_notes: str, num_questions: int) -> List[Dict[str, str]]:
        """
        Generate questions using rule-based approach
        """
        questions = []
        
        # Extract key terms and concepts
        key_terms = self._extract_key_terms(study_notes)
        sentences = self._split_into_sentences(study_notes)
        
        # Generate different types of questions
        question_types = [
            self._generate_definition_questions,
            self._generate_concept_questions,
            self._generate_application_questions,
            self._generate_comparison_questions,
            self._generate_process_questions
        ]
        
        for i, question_func in enumerate(question_types):
            if len(questions) >= num_questions:
                break
            question = question_func(study_notes, key_terms, sentences)
            if question:
                questions.append(question)
        
        # Fill remaining slots with general questions
        while len(questions) < num_questions:
            questions.append(self._generate_general_question(study_notes, key_terms))
        
        return questions[:num_questions]
    
    def _extract_key_terms(self, text: str) -> List[str]:
        """
        Extract key terms from the text
        """
        # Simple key term extraction
        words = re.findall(r'\b[A-Z][a-z]+\b|\b[a-z]{4,}\b', text.lower())
        
        # Filter out common words
        common_words = {'this', 'that', 'with', 'from', 'they', 'been', 'have', 'were', 'said', 'each', 'which', 'their', 'time', 'will', 'about', 'there', 'could', 'other', 'after', 'first', 'well', 'also', 'new', 'want', 'because', 'any', 'these', 'give', 'day', 'most', 'us', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can', 'shall'}
        
        key_terms = [word for word in words if word not in common_words and len(word) > 3]
        
        # Return unique terms, limited to top 10
        return list(set(key_terms))[:10]
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences
        """
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def _generate_definition_questions(self, text: str, key_terms: List[str], sentences: List[str]) -> Dict[str, str]:
        """
        Generate definition-based questions
        """
        if not key_terms:
            return None
        
        term = key_terms[0]
        return {
            'question': f'What is {term}?',
            'answer': f'{term} is a key concept discussed in the study material. It refers to the specific meaning and context as described in the notes.'
        }
    
    def _generate_concept_questions(self, text: str, key_terms: List[str], sentences: List[str]) -> Dict[str, str]:
        """
        Generate concept-based questions
        """
        if len(key_terms) < 2:
            return None
        
        return {
            'question': f'How do {key_terms[0]} and {key_terms[1]} relate to each other?',
            'answer': f'The relationship between {key_terms[0]} and {key_terms[1]} is explained in the study material, showing their interconnected nature and dependencies.'
        }
    
    def _generate_application_questions(self, text: str, key_terms: List[str], sentences: List[str]) -> Dict[str, str]:
        """
        Generate application-based questions
        """
        return {
            'question': 'What are the practical applications of the concepts discussed?',
            'answer': 'The practical applications include real-world scenarios where these concepts can be applied, such as problem-solving, analysis, and decision-making situations.'
        }
    
    def _generate_comparison_questions(self, text: str, key_terms: List[str], sentences: List[str]) -> Dict[str, str]:
        """
        Generate comparison-based questions
        """
        return {
            'question': 'What are the main differences between the key concepts mentioned?',
            'answer': 'The main differences lie in their specific characteristics, functions, and applications as outlined in the study material.'
        }
    
    def _generate_process_questions(self, text: str, key_terms: List[str], sentences: List[str]) -> Dict[str, str]:
        """
        Generate process-based questions
        """
        return {
            'question': 'What is the process or sequence of events described?',
            'answer': 'The process involves a series of steps or stages that are outlined in the study material, each building upon the previous one.'
        }
    
    def _generate_general_question(self, text: str, key_terms: List[str]) -> Dict[str, str]:
        """
        Generate a general question about the material
        """
        return {
            'question': 'What are the most important takeaways from this study material?',
            'answer': 'The most important takeaways include the core concepts, key relationships, and practical insights that provide a foundation for understanding and application.'
        }
    
    def _generate_fallback_questions(self, study_notes: str, num_questions: int) -> List[Dict[str, str]]:
        """
        Generate fallback questions when AI generation fails
        """
        fallback_questions = [
            {
                'question': 'What is the main topic or subject of these study notes?',
                'answer': 'The main topic covers the key concepts and information presented in the study material.'
            },
            {
                'question': 'What are the key points or important concepts mentioned?',
                'answer': 'The key points include the main ideas, definitions, and important relationships outlined in the notes.'
            },
            {
                'question': 'How would you summarize the main ideas in your own words?',
                'answer': 'The main ideas can be summarized by focusing on the core concepts and their interconnections as described in the material.'
            },
            {
                'question': 'What questions do you still have about this material?',
                'answer': 'This is a reflective question to help identify areas that need further study or clarification.'
            },
            {
                'question': 'How can you apply this knowledge in practice?',
                'answer': 'This knowledge can be applied in real-world scenarios, problem-solving situations, and practical applications relevant to the subject matter.'
            }
        ]
        
        return fallback_questions[:num_questions]

# Example usage and testing
if __name__ == "__main__":
    # Test the AI integration
    generator = AIQuestionGenerator()
    
    sample_text = """
    Photosynthesis is the process by which plants convert light energy into chemical energy. 
    This process occurs in the chloroplasts of plant cells and involves two main stages: 
    the light-dependent reactions and the Calvin cycle. In the light-dependent reactions, 
    chlorophyll absorbs light energy and converts it into chemical energy in the form of ATP and NADPH.
    """
    
    questions = generator.generate_questions_from_text(sample_text, 5)
    
    print("Generated Questions:")
    for i, q in enumerate(questions, 1):
        print(f"\n{i}. {q['question']}")
        print(f"   Answer: {q['answer']}")


