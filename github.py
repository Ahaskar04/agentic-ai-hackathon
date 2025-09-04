import requests
import time
import json
from datetime import datetime, timedelta
from collections import defaultdict, Counter
from typing import Dict, List, Optional, Any
import os
from dataclasses import dataclass

@dataclass
class GitHubProfileInsights:
    """Data structure for GitHub profile analysis results"""
    username: str
    basic_info: Dict[str, Any]
    technical_skills: Dict[str, int]
    experience_level: str
    recent_activity: List[Dict[str, Any]]
    repository_analysis: Dict[str, Any]
    suggested_questions: List[str]
    interview_context: Dict[str, Any]

class GitHubProfileEnrichmentAgent:
    """
    GitHub Profile Enrichment Agent for Interview Enhancement
    
    Analyzes GitHub profiles to provide interview preparation insights,
    technical skill assessment, and targeted question suggestions.
    """
    
    def __init__(self, github_token: Optional[str] = None):
        """
        Initialize the GitHub agent
        
        Args:
            github_token: GitHub personal access token for API authentication
        """
        self.github_token = github_token or os.getenv('GITHUB_TOKEN')
        self.base_url = "https://api.github.com"
        self.session = requests.Session()
        
        if self.github_token:
            self.session.headers.update({
                'Authorization': f'token {self.github_token}',
                'Accept': 'application/vnd.github.v3+json'
            })
        
        # Rate limiting tracking
        self.last_request_time = 0
        self.requests_made = 0
        
        # Technical skill keywords for analysis
        self.tech_keywords = {
            'python': ['python', 'django', 'flask', 'fastapi', 'pandas', 'numpy', 'tensorflow', 'pytorch'],
            'javascript': ['javascript', 'js', 'react', 'node', 'vue', 'angular', 'express', 'next'],
            'java': ['java', 'spring', 'maven', 'gradle', 'junit'],
            'cpp': ['cpp', 'c++', 'cmake', 'boost'],
            'go': ['go', 'golang', 'gin', 'gorilla'],
            'rust': ['rust', 'cargo', 'tokio'],
            'typescript': ['typescript', 'ts'],
            'php': ['php', 'laravel', 'symfony', 'composer'],
            'ruby': ['ruby', 'rails', 'gem'],
            'swift': ['swift', 'ios', 'xcode'],
            'kotlin': ['kotlin', 'android'],
            'scala': ['scala', 'akka', 'play'],
            'databases': ['sql', 'mysql', 'postgresql', 'mongodb', 'redis', 'elasticsearch'],
            'cloud': ['aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform'],
            'devops': ['ci/cd', 'jenkins', 'github-actions', 'gitlab-ci', 'ansible'],
            'frontend': ['html', 'css', 'sass', 'webpack', 'babel', 'tailwind'],
            'mobile': ['android', 'ios', 'react-native', 'flutter'],
            'ml/ai': ['machine-learning', 'deep-learning', 'nlp', 'computer-vision', 'data-science']
        }
    
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Optional[Dict]:
        """
        Make rate-limited GitHub API request
        
        Args:
            endpoint: API endpoint (without base URL)
            params: Query parameters
            
        Returns:
            JSON response or None if failed
        """
        # Simple rate limiting (1 request per second)
        current_time = time.time()
        if current_time - self.last_request_time < 1:
            time.sleep(1 - (current_time - self.last_request_time))
        
        try:
            url = f"{self.base_url}/{endpoint}"
            response = self.session.get(url, params=params)
            self.last_request_time = time.time()
            self.requests_made += 1
            
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                print(f"GitHub user/resource not found: {endpoint}")
                return None
            elif response.status_code == 403:
                print(f"GitHub API rate limit exceeded or forbidden: {response.headers.get('X-RateLimit-Remaining', 'Unknown')}")
                return None
            else:
                print(f"GitHub API error {response.status_code}: {response.text}")
                return None
                
        except Exception as e:
            print(f"Request failed: {str(e)}")
            return None
    
    def get_user_profile(self, username: str) -> Optional[Dict]:
        """Get basic user profile information"""
        return self._make_request(f"users/{username}")
    
    def get_user_repositories(self, username: str, max_repos: int = 50) -> List[Dict]:
        """Get user's repositories with detailed information"""
        repos = []
        page = 1
        per_page = min(30, max_repos)
        
        while len(repos) < max_repos:
            repo_data = self._make_request(
                f"users/{username}/repos",
                params={
                    'page': page,
                    'per_page': per_page,
                    'sort': 'updated',
                    'type': 'all'
                }
            )
            
            if not repo_data or len(repo_data) == 0:
                break
                
            repos.extend(repo_data)
            page += 1
            
            if len(repo_data) < per_page:
                break
        
        return repos[:max_repos]
    
    def get_user_events(self, username: str, max_events: int = 30) -> List[Dict]:
        """Get user's recent activity events"""
        return self._make_request(f"users/{username}/events", params={'per_page': max_events}) or []
    
    def analyze_technical_skills(self, repositories: List[Dict]) -> Dict[str, int]:
        """Analyze technical skills from repository languages and descriptions"""
        skill_scores = defaultdict(int)
        language_usage = Counter()
        
        for repo in repositories:
            # Count programming languages
            if repo.get('language'):
                language_usage[repo['language'].lower()] += 1
            
            # Analyze repository name and description for tech keywords
            text_content = f"{repo.get('name', '')} {repo.get('description', '')}".lower()
            
            for category, keywords in self.tech_keywords.items():
                for keyword in keywords:
                    if keyword in text_content:
                        skill_scores[category] += 1
        
        # Add language usage to skills
        for lang, count in language_usage.items():
            if lang in ['python', 'javascript', 'java', 'typescript', 'go', 'rust', 'php', 'ruby', 'swift', 'kotlin']:
                skill_scores[lang] += count * 2  # Weight actual language usage higher
        
        return dict(skill_scores)
    
    def assess_experience_level(self, profile: Dict, repositories: List[Dict], skills: Dict[str, int]) -> str:
        """Assess developer experience level based on profile and activity"""
        from datetime import timezone
        
        # Fix: Make both datetimes timezone-aware
        account_created = datetime.fromisoformat(profile['created_at'].replace('Z', '+00:00'))
        current_time = datetime.now(timezone.utc)
        account_age = current_time - account_created
        years_active = account_age.days / 365.25
        
        total_repos = len(repositories)
        total_stars = sum(repo.get('stargazers_count', 0) for repo in repositories)
        total_forks = sum(repo.get('forks_count', 0) for repo in repositories)
        skill_diversity = len(skills)
        
        score = 0
        
        # Years of activity
        if years_active >= 5:
            score += 3
        elif years_active >= 2:
            score += 2
        elif years_active >= 1:
            score += 1
        
        # Repository count and quality
        if total_repos >= 50:
            score += 2
        elif total_repos >= 20:
            score += 1
        
        # Community engagement
        if total_stars >= 100:
            score += 2
        elif total_stars >= 20:
            score += 1
        
        # Skill diversity
        if skill_diversity >= 8:
            score += 2
        elif skill_diversity >= 5:
            score += 1
        
        # Experience level classification
        if score >= 8:
            return "Senior"
        elif score >= 5:
            return "Mid-Level"
        elif score >= 2:
            return "Junior"
        else:
            return "Entry-Level"
    
    def generate_interview_questions(self, insights: Dict) -> List[str]:
        """Generate targeted interview questions based on profile analysis"""
        questions = []
        skills = insights.get('technical_skills', {})
        experience = insights.get('experience_level', 'Entry-Level')
        repos = insights.get('repository_analysis', {})
        
        # Questions based on top skills
        top_skills = sorted(skills.items(), key=lambda x: x[1], reverse=True)[:3]
        
        for skill, count in top_skills:
            if skill == 'python':
                if experience in ['Senior', 'Mid-Level']:
                    questions.append(f"I see you have extensive Python experience ({count} projects). Can you walk me through a challenging Python optimization problem you've solved?")
                else:
                    questions.append(f"Tell me about your Python experience. What's your favorite Python library and why?")
            
            elif skill == 'javascript':
                questions.append(f"You have {count} JavaScript-related projects. How do you handle asynchronous programming in JavaScript?")
            
            elif skill == 'databases':
                questions.append(f"I notice database work in your projects. Can you explain a complex query you've written recently?")
            
            elif skill == 'cloud':
                questions.append(f"You seem to work with cloud technologies. What's your experience with containerization and deployment?")
            
            elif skill == 'ml/ai':
                questions.append(f"Tell me about your machine learning projects. What algorithms have you implemented from scratch?")
        
        # Questions based on repository patterns
        if repos.get('has_original_projects'):
            questions.append("I see you've created several original projects. What motivated you to start your most challenging project?")
        
        if repos.get('contributes_to_others'):
            questions.append("You contribute to open source projects. How do you approach code reviews and collaboration?")
        
        # Experience-level specific questions
        if experience == 'Senior':
            questions.append("Given your extensive experience, how do you approach system design and architecture decisions?")
        elif experience == 'Junior':
            questions.append("What's been your biggest learning experience while working on your projects?")
        
        return questions[:6]  # Limit to 6 targeted questions
    
    def analyze_repository_patterns(self, repositories: List[Dict]) -> Dict[str, Any]:
        """Analyze patterns in repository activity and types"""
        if not repositories:
            return {}
        
        analysis = {
            'total_repos': len(repositories),
            'original_projects': 0,
            'forks': 0,
            'has_readme_count': 0,
            'recent_activity_count': 0,
            'total_stars': 0,
            'total_forks': 0,
            'languages': Counter(),
            'has_original_projects': False,
            'contributes_to_others': False,
            'active_maintainer': False
        }
        
        from datetime import timezone
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=90)
        
        for repo in repositories:
            if repo.get('fork'):
                analysis['forks'] += 1
            else:
                analysis['original_projects'] += 1
            
            if repo.get('has_issues') or repo.get('description'):
                analysis['has_readme_count'] += 1
            
            # Check recent activity
            updated = datetime.fromisoformat(repo['updated_at'].replace('Z', '+00:00'))
            if updated > cutoff_date:
                analysis['recent_activity_count'] += 1
            
            analysis['total_stars'] += repo.get('stargazers_count', 0)
            analysis['total_forks'] += repo.get('forks_count', 0)
            
            if repo.get('language'):
                analysis['languages'][repo['language']] += 1
        
        # Determine contribution patterns
        analysis['has_original_projects'] = analysis['original_projects'] > 0
        analysis['contributes_to_others'] = analysis['forks'] > 0
        analysis['active_maintainer'] = analysis['recent_activity_count'] >= 3
        
        return analysis
    
    def generate_interview_context(self, insights: GitHubProfileInsights) -> Dict[str, Any]:
        """Generate contextual information for interviewers"""
        context = {
            'candidate_strengths': [],
            'areas_to_explore': [],
            'red_flags': [],
            'interview_approach': '',
            'technical_focus_areas': []
        }
        
        skills = insights.technical_skills
        experience = insights.experience_level
        repos = insights.repository_analysis
        
        # Identify strengths
        if repos.get('has_original_projects'):
            context['candidate_strengths'].append("Creates original projects - shows initiative and creativity")
        
        if repos.get('contributes_to_others'):
            context['candidate_strengths'].append("Contributes to open source - good collaboration skills")
        
        if repos.get('active_maintainer'):
            context['candidate_strengths'].append("Recent activity - actively developing")
        
        top_skill = max(skills.items(), key=lambda x: x[1])[0] if skills else None
        if top_skill:
            context['technical_focus_areas'].append(f"Strong in {top_skill} - can dive deep into technical details")
        
        # Areas to explore
        if len(skills) > 5:
            context['areas_to_explore'].append("Diverse skill set - ask about learning approach and adaptability")
        
        if experience == 'Senior':
            context['areas_to_explore'].append("Leadership and mentoring experience")
            context['interview_approach'] = "Focus on system design, architecture decisions, and team collaboration"
        elif experience == 'Entry-Level':
            context['areas_to_explore'].append("Learning ability and problem-solving approach")
            context['interview_approach'] = "Focus on fundamentals, learning examples, and growth potential"
        
        # Potential concerns
        if repos.get('recent_activity_count', 0) == 0:
            context['red_flags'].append("No recent GitHub activity - may not be actively coding")
        
        if repos.get('total_repos', 0) < 5 and experience != 'Entry-Level':
            context['red_flags'].append("Limited project portfolio for experience level")
        
        return context
    
    def enrich_candidate_profile(self, github_username: str) -> Optional[GitHubProfileInsights]:
        """
        Main method to enrich candidate profile for interview preparation
        
        Args:
            github_username: GitHub username to analyze
            
        Returns:
            GitHubProfileInsights object with comprehensive analysis
        """
        print(f"Analyzing GitHub profile: {github_username}")
        
        # Get basic profile
        profile = self.get_user_profile(github_username)
        if not profile:
            return None
        
        # Get repositories and activity
        repositories = self.get_user_repositories(github_username)
        recent_activity = self.get_user_events(github_username)
        
        # Perform analysis
        technical_skills = self.analyze_technical_skills(repositories)
        experience_level = self.assess_experience_level(profile, repositories, technical_skills)
        repository_analysis = self.analyze_repository_patterns(repositories)
        
        # Create insights object
        insights = GitHubProfileInsights(
            username=github_username,
            basic_info={
                'name': profile.get('name', 'N/A'),
                'bio': profile.get('bio', 'N/A'),
                'location': profile.get('location', 'N/A'),
                'company': profile.get('company', 'N/A'),
                'followers': profile.get('followers', 0),
                'following': profile.get('following', 0),
                'public_repos': profile.get('public_repos', 0),
                'account_created': profile.get('created_at', 'N/A')
            },
            technical_skills=technical_skills,
            experience_level=experience_level,
            recent_activity=recent_activity[:5],  # Last 5 activities
            repository_analysis=repository_analysis,
            suggested_questions=[],
            interview_context={}
        )
        
        # Generate questions and context
        insights.suggested_questions = self.generate_interview_questions(insights.__dict__)
        insights.interview_context = self.generate_interview_context(insights)
        
        print(f"Analysis complete. Experience level: {experience_level}")
        print(f"Top skills: {list(technical_skills.keys())[:3]}")
        print(f"Generated {len(insights.suggested_questions)} targeted questions")
        
        return insights

# Example usage and testing
if __name__ == "__main__":
    # Initialize agent (add your GitHub token for better rate limits)
    agent = GitHubProfileEnrichmentAgent()
    
    # Test with a public GitHub profile
    test_username = "aadijha14"  # Linux creator as example
    
    insights = agent.enrich_candidate_profile(test_username)
    
    if insights:
        print(f"\n=== Profile Analysis for {insights.username} ===")
        print(f"Experience Level: {insights.experience_level}")
        print(f"Top Technical Skills: {list(insights.technical_skills.keys())[:5]}")
        print(f"\nSuggested Interview Questions:")
        for i, question in enumerate(insights.suggested_questions, 1):
            print(f"{i}. {question}")
        
        print(f"\nInterview Context:")
        print(f"Candidate Strengths: {insights.interview_context.get('candidate_strengths', [])}")
        print(f"Areas to Explore: {insights.interview_context.get('areas_to_explore', [])}")
        
        # Save results to JSON for integration with your FastAPI
        with open(f"{test_username}_analysis.json", "w") as f:
            json.dump({
                'username': insights.username,
                'basic_info': insights.basic_info,
                'technical_skills': insights.technical_skills,
                'experience_level': insights.experience_level,
                'suggested_questions': insights.suggested_questions,
                'interview_context': insights.interview_context,
                'repository_analysis': insights.repository_analysis
            }, f, indent=2)
        
        print(f"\nAnalysis saved to {test_username}_analysis.json")
    else:
        print("Failed to analyze profile")