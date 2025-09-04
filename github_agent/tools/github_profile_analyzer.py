import requests
import time
import os
import sys
from datetime import datetime, timezone, timedelta
from collections import defaultdict, Counter
from typing import Dict, List, Optional, Any
from google.adk.tools import FunctionTool
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

def analyze_github_profile(username: str, github_token: Optional[str] = None) -> Dict[str, Any]:
    """
    Collect comprehensive GitHub profile data for interview preparation analysis.
    
    Args:
        username: GitHub username to analyze
        github_token: Optional GitHub personal access token for higher rate limits
        
    Returns:
        Raw data dictionary containing:
        - profile: Basic user information (name, bio, location, company, etc.)
        - repositories: Repository data with languages, stars, forks, activity
        - technical_indicators: Programming languages and technology keywords found
        - activity_metrics: Account age, contribution patterns, engagement data
        - popular_projects: Most starred repositories with details
    """
    
    # Initialize GitHub API client
    github_token = github_token or os.getenv('GITHUB_TOKEN')
    base_url = "https://api.github.com"
    session = requests.Session()
    
    if github_token:
        session.headers.update({
            'Authorization': f'token {github_token}',
            'Accept': 'application/vnd.github.v3+json'
        })
    
    # Rate limiting tracking
    last_request_time = 0
    requests_made = 0
    
    def make_request(endpoint: str, params: Optional[Dict] = None) -> Optional[Dict]:
        """Make rate-limited GitHub API request"""
        nonlocal last_request_time, requests_made
        
        # Simple rate limiting (1 request per second)
        current_time = time.time()
        if current_time - last_request_time < 1:
            time.sleep(1 - (current_time - last_request_time))
        
        try:
            url = f"{base_url}/{endpoint}"
            response = session.get(url, params=params)
            last_request_time = time.time()
            requests_made += 1
            
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                return None
            elif response.status_code == 403:
                print(f"GitHub API rate limit exceeded")
                return None
            else:
                print(f"GitHub API error {response.status_code}")
                return None
                
        except Exception as e:
            print(f"Request failed: {str(e)}")
            return None
    
    # Technology keywords to identify in repository content
    tech_keywords = [
        # Languages
        'python', 'javascript', 'java', 'typescript', 'go', 'rust', 'php', 'ruby', 'swift', 'kotlin', 'scala', 'cpp', 'c++',
        # Web frameworks
        'react', 'vue', 'angular', 'django', 'flask', 'fastapi', 'express', 'next', 'laravel', 'rails', 'spring',
        # Databases
        'sql', 'mysql', 'postgresql', 'mongodb', 'redis', 'elasticsearch', 'sqlite',
        # Cloud/DevOps
        'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform', 'jenkins', 'github-actions', 'ci/cd',
        # Data/ML
        'tensorflow', 'pytorch', 'pandas', 'numpy', 'machine-learning', 'deep-learning', 'data-science', 'nlp',
        # Mobile
        'android', 'ios', 'react-native', 'flutter',
        # Tools
        'webpack', 'babel', 'maven', 'gradle', 'cmake', 'npm', 'yarn'
    ]
    
    print(f"Collecting GitHub data for: {username}")
    
    # Get basic profile
    profile = make_request(f"users/{username}")
    if not profile:
        return {
            'error': f'GitHub user "{username}" not found',
            'username': username,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
    
    # Get repositories
    repositories = []
    page = 1
    max_repos = 100  # Get more repos for better analysis
    
    while len(repositories) < max_repos:
        repo_data = make_request(
            f"users/{username}/repos",
            params={
                'page': page,
                'per_page': 100,
                'sort': 'updated',
                'type': 'all'
            }
        )
        
        if not repo_data or len(repo_data) == 0:
            break
            
        repositories.extend(repo_data)
        page += 1
        
        if len(repo_data) < 100:
            break
    
    repositories = repositories[:max_repos]
    
    # Extract technology indicators from repositories
    tech_mentions = defaultdict(int)
    languages_used = Counter()
    
    for repo in repositories:
        # Count actual programming languages
        if repo.get('language'):
            languages_used[repo['language']] += 1
        
        # Search for technology keywords in repo names and descriptions
        repo_text = f"{repo.get('name', '')} {repo.get('description', '')}".lower()
        
        for tech in tech_keywords:
            if tech in repo_text:
                tech_mentions[tech] += 1
    
    # Calculate account metrics
    account_created = datetime.fromisoformat(profile['created_at'].replace('Z', '+00:00'))
    current_time = datetime.now(timezone.utc)
    account_age_days = (current_time - account_created).days
    account_age_years = account_age_days / 365.25
    
    # Repository statistics
    total_stars = sum(repo.get('stargazers_count', 0) for repo in repositories)
    total_forks = sum(repo.get('forks_count', 0) for repo in repositories)
    original_repos = [repo for repo in repositories if not repo.get('fork', False)]
    forked_repos = [repo for repo in repositories if repo.get('fork', False)]
    
    # Recent activity (last 90 days)
    recent_cutoff = datetime.now(timezone.utc) - timedelta(days=90)
    recent_repos = []
    
    for repo in repositories:
        try:
            updated = datetime.fromisoformat(repo['updated_at'].replace('Z', '+00:00'))
            if updated > recent_cutoff:
                recent_repos.append(repo)
        except (ValueError, KeyError):
            continue
    
    # Popular projects (repos with significant engagement)
    popular_projects = []
    for repo in repositories:
        stars = repo.get('stargazers_count', 0)
        forks = repo.get('forks_count', 0)
        
        # Include repos with decent engagement or recent activity
        if stars > 3 or forks > 1 or repo in recent_repos[:10]:
            popular_projects.append({
                'name': repo.get('name'),
                'description': repo.get('description', ''),
                'language': repo.get('language'),
                'stars': stars,
                'forks': forks,
                'is_fork': repo.get('fork', False),
                'created_at': repo.get('created_at'),
                'updated_at': repo.get('updated_at'),
                'size_kb': repo.get('size', 0),
                'topics': repo.get('topics', []),
                'has_issues': repo.get('has_issues', False),
                'has_projects': repo.get('has_projects', False),
                'has_wiki': repo.get('has_wiki', False)
            })
    
    # Sort by engagement (stars + forks)
    popular_projects.sort(key=lambda x: x['stars'] + x['forks'], reverse=True)
    popular_projects = popular_projects[:10]  # Top 10
    
    # Build comprehensive result with raw data
    result = {
        'username': username,
        'profile': {
            'name': profile.get('name'),
            'bio': profile.get('bio'),
            'location': profile.get('location'),
            'company': profile.get('company'),
            'blog': profile.get('blog'),
            'twitter_username': profile.get('twitter_username'),
            'email': profile.get('email'),
            'hireable': profile.get('hireable'),
            'followers': profile.get('followers', 0),
            'following': profile.get('following', 0),
            'public_repos': profile.get('public_repos', 0),
            'public_gists': profile.get('public_gists', 0),
            'account_created': profile.get('created_at'),
            'last_activity': profile.get('updated_at')
        },
        'repositories': {
            'total_count': len(repositories),
            'original_count': len(original_repos),
            'forked_count': len(forked_repos),
            'recent_activity_count': len(recent_repos),
            'total_stars_received': total_stars,
            'total_forks_received': total_forks,
            'languages_used': dict(languages_used),
            'average_repo_size_kb': sum(repo.get('size', 0) for repo in repositories) / len(repositories) if repositories else 0
        },
        'technical_indicators': {
            'programming_languages': dict(languages_used),
            'technology_mentions': dict(tech_mentions),
            'unique_technologies_mentioned': len(tech_mentions),
            'primary_language': languages_used.most_common(1)[0][0] if languages_used else None,
            'language_diversity': len(languages_used)
        },
        'activity_metrics': {
            'account_age_days': account_age_days,
            'account_age_years': round(account_age_years, 1),
            'repos_per_year': round(len(repositories) / account_age_years, 1) if account_age_years > 0 else 0,
            'stars_per_repo': round(total_stars / len(repositories), 1) if repositories else 0,
            'recent_repos_last_90_days': len(recent_repos),
            'contribution_pattern': {
                'creates_original_projects': len(original_repos) > 0,
                'forks_others_projects': len(forked_repos) > 0,
                'ratio_original_to_forks': round(len(original_repos) / len(forked_repos), 2) if forked_repos else float('inf'),
                'actively_maintains_projects': len(recent_repos) >= 3
            }
        },
        'popular_projects': popular_projects,
        'analysis_metadata': {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'repositories_analyzed': len(repositories),
            'api_requests_made': requests_made,
            'rate_limit_hit': False  # Could be enhanced to track this
        }
    }
    
    print(f"Data collection complete. Found {len(repositories)} repositories")
    print(f"Languages: {list(languages_used.keys())[:5]}")
    print(f"Account age: {round(account_age_years, 1)} years")
    
    return result


# Create the tool for Google ADK
profile_tool = FunctionTool(func=analyze_github_profile)


# Example usage
if __name__ == "__main__":
    result = analyze_github_profile("aadijha14")
    
    if 'error' not in result:
        print(f"\nProfile Analysis for: {result['username']}")
        print(f"Account Age: {result['activity_metrics']['account_age_years']} years")
        print(f"Total Repos: {result['repositories']['total_count']}")
        print(f"Primary Language: {result['technical_indicators']['primary_language']}")
        print(f"Stars Received: {result['repositories']['total_stars_received']}")
        print(f"Recent Activity: {result['repositories']['recent_activity_count']} repos in last 90 days")
    else:
        print(f"Error: {result['error']}")