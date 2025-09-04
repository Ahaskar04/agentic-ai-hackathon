import requests
import time
import os
import sys
from datetime import datetime, timezone, timedelta
from collections import Counter, defaultdict
from typing import Dict, List, Optional, Any
from google.adk.tools import FunctionTool
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

def analyze_github_activity(username: str, github_token: Optional[str] = None, days_to_analyze: int = 90) -> Dict[str, Any]:
    """
    Collect GitHub user's recent activity data for interview analysis.
    
    Args:
        username: GitHub username to analyze
        github_token: Optional GitHub personal access token for higher rate limits  
        days_to_analyze: Number of days of activity to collect (default: 90)
        
    Returns:
        Raw activity data dictionary containing:
        - recent_events: List of recent GitHub activities with details
        - activity_summary: Event counts, frequency, and timing data
        - collaboration_data: Pull requests, code reviews, external contributions
        - repository_interactions: Which repos the user has been active in
        - time_patterns: Daily/weekly activity distribution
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
    
    print(f"Collecting GitHub activity for: {username} (last {days_to_analyze} days)")
    
    # Get user events (GitHub's public events)
    all_events = []
    page = 1
    max_events = 300
    
    while len(all_events) < max_events:
        event_data = make_request(
            f"users/{username}/events",
            params={'page': page, 'per_page': 100}
        )
        
        if not event_data or len(event_data) == 0:
            break
            
        all_events.extend(event_data)
        page += 1
        
        if len(event_data) < 100:
            break
    
    if not all_events:
        return {
            'error': f'No recent activity found for GitHub user "{username}"',
            'username': username,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
    
    # Filter events to specified time period
    cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_to_analyze)
    recent_events = []
    
    for event in all_events:
        try:
            created_at = datetime.fromisoformat(event['created_at'].replace('Z', '+00:00'))
            if created_at >= cutoff_date:
                recent_events.append(event)
        except (ValueError, KeyError):
            continue
    
    # Initialize data structures
    event_summaries = []
    collaboration_data = {
        'pull_requests_created': 0,
        'pull_requests_reviewed': 0,
        'issues_opened': 0,
        'issues_commented': 0,
        'commits_pushed': 0,
        'repositories_contributed_to': set(),
        'external_repositories': set(),  # Repos not owned by user
        'code_review_comments': 0
    }
    
    repository_interactions = Counter()
    event_types = Counter()
    daily_activity = defaultdict(int)
    weekly_activity = defaultdict(int)
    hourly_activity = defaultdict(int)
    
    # Process each event
    for event in recent_events:
        try:
            event_type = event.get('type', 'Unknown')
            created_at = datetime.fromisoformat(event['created_at'].replace('Z', '+00:00'))
            repo_name = event.get('repo', {}).get('name', 'Unknown')
            payload = event.get('payload', {})
            
            # Track event types
            event_types[event_type] += 1
            
            # Track repository interactions
            if repo_name != 'Unknown':
                repository_interactions[repo_name] += 1
                collaboration_data['repositories_contributed_to'].add(repo_name)
                
                # Check if external repository (not owned by user)
                if not repo_name.startswith(f"{username}/"):
                    collaboration_data['external_repositories'].add(repo_name)
            
            # Track time patterns
            day_key = created_at.strftime('%Y-%m-%d')
            week_key = created_at.strftime('%Y-W%U')
            hour_key = created_at.strftime('%H')
            
            daily_activity[day_key] += 1
            weekly_activity[week_key] += 1
            hourly_activity[hour_key] += 1
            
            # Process specific event types for collaboration metrics
            if event_type == 'PushEvent':
                commits = payload.get('commits', [])
                collaboration_data['commits_pushed'] += len(commits)
                
            elif event_type == 'PullRequestEvent':
                collaboration_data['pull_requests_created'] += 1
                
            elif event_type == 'IssuesEvent':
                action = payload.get('action', '')
                if action == 'opened':
                    collaboration_data['issues_opened'] += 1
                else:
                    collaboration_data['issues_commented'] += 1
                    
            elif event_type == 'PullRequestReviewEvent':
                collaboration_data['pull_requests_reviewed'] += 1
                
            elif event_type == 'PullRequestReviewCommentEvent':
                collaboration_data['code_review_comments'] += 1
            
            # Create event summary for recent events (top 15)
            if len(event_summaries) < 15:
                event_summary = {
                    'type': event_type,
                    'repository': repo_name,
                    'timestamp': created_at.isoformat(),
                    'days_ago': (datetime.now(timezone.utc) - created_at).days,
                    'description': _generate_event_description(event_type, repo_name, payload),
                    'is_external_repo': not repo_name.startswith(f"{username}/") if repo_name != 'Unknown' else False
                }
                event_summaries.append(event_summary)
                
        except (ValueError, KeyError) as e:
            continue
    
    # Convert sets to lists for JSON serialization
    collaboration_data['repositories_contributed_to'] = list(collaboration_data['repositories_contributed_to'])
    collaboration_data['external_repositories'] = list(collaboration_data['external_repositories'])
    
    # Calculate activity frequency patterns
    now = datetime.now(timezone.utc)
    last_7_days = now - timedelta(days=7)
    last_30_days = now - timedelta(days=30)
    
    events_last_7_days = len([e for e in recent_events if datetime.fromisoformat(e['created_at'].replace('Z', '+00:00')) >= last_7_days])
    events_last_30_days = len([e for e in recent_events if datetime.fromisoformat(e['created_at'].replace('Z', '+00:00')) >= last_30_days])
    
    # Calculate activity streak (consecutive days with activity)
    sorted_days = sorted(daily_activity.keys(), reverse=True)
    current_streak = 0
    for day in sorted_days:
        if daily_activity[day] > 0:
            current_streak += 1
        else:
            break
    
    # Build comprehensive result
    result = {
        'username': username,
        'recent_events': event_summaries,
        'activity_summary': {
            'total_events': len(recent_events),
            'days_analyzed': days_to_analyze,
            'events_last_7_days': events_last_7_days,
            'events_last_30_days': events_last_30_days,
            'average_events_per_day': round(len(recent_events) / days_to_analyze, 2),
            'most_active_day': max(daily_activity.items(), key=lambda x: x[1]) if daily_activity else None,
            'current_activity_streak_days': current_streak,
            'total_active_days': len([day for day, count in daily_activity.items() if count > 0]),
            'event_type_breakdown': dict(event_types)
        },
        'collaboration_data': collaboration_data,
        'repository_interactions': {
            'total_repositories_active_in': len(repository_interactions),
            'external_repositories_count': len(collaboration_data['external_repositories']),
            'most_active_repositories': dict(repository_interactions.most_common(10)),
            'external_contribution_ratio': round(
                len(collaboration_data['external_repositories']) / len(collaboration_data['repositories_contributed_to']), 2
            ) if collaboration_data['repositories_contributed_to'] else 0
        },
        'time_patterns': {
            'daily_distribution': dict(daily_activity),
            'weekly_distribution': dict(weekly_activity),
            'hourly_distribution': dict(hourly_activity),
            'most_active_hour': max(hourly_activity.items(), key=lambda x: x[1])[0] if hourly_activity else None,
            'weekend_activity': sum([
                daily_activity[day] for day in daily_activity 
                if datetime.strptime(day, '%Y-%m-%d').weekday() >= 5
            ]),
            'weekday_activity': sum([
                daily_activity[day] for day in daily_activity 
                if datetime.strptime(day, '%Y-%m-%d').weekday() < 5
            ])
        },
        'analysis_metadata': {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'days_analyzed': days_to_analyze,
            'total_events_found': len(all_events),
            'recent_events_analyzed': len(recent_events),
            'api_requests_made': requests_made
        }
    }
    
    print(f"Activity data collection complete.")
    print(f"Recent events found: {len(recent_events)}")
    print(f"Repositories active in: {len(repository_interactions)}")
    print(f"External contributions: {len(collaboration_data['external_repositories'])}")
    
    return result


def _generate_event_description(event_type: str, repo_name: str, payload: Dict[str, Any]) -> str:
    """Generate human-readable description for activity events"""
    
    if event_type == 'PushEvent':
        commits = payload.get('commits', [])
        return f"Pushed {len(commits)} commit(s)"
        
    elif event_type == 'PullRequestEvent':
        action = payload.get('action', 'unknown')
        return f"{action.capitalize()} pull request"
        
    elif event_type == 'IssuesEvent':
        action = payload.get('action', 'unknown')
        return f"{action.capitalize()} issue"
        
    elif event_type == 'CreateEvent':
        ref_type = payload.get('ref_type', 'repository')
        return f"Created {ref_type}"
        
    elif event_type == 'ForkEvent':
        return "Forked repository"
        
    elif event_type == 'WatchEvent':
        return "Starred repository"
        
    elif event_type == 'PullRequestReviewEvent':
        action = payload.get('action', 'unknown')
        return f"{action.capitalize()} pull request review"
        
    elif event_type == 'PullRequestReviewCommentEvent':
        return "Commented on pull request review"
        
    elif event_type == 'IssueCommentEvent':
        return "Commented on issue"
        
    else:
        return event_type.replace('Event', '').lower()


# Create the tool for Google ADK
activity_tool = FunctionTool(func=analyze_github_activity)


# Example usage
if __name__ == "__main__":
    result = analyze_github_activity("aadijha14", days_to_analyze=90)
    
    if 'error' not in result:
        print(f"\nActivity Analysis for: {result['username']}")
        print(f"Total Events: {result['activity_summary']['total_events']}")
        print(f"Events Last 7 Days: {result['activity_summary']['events_last_7_days']}")
        print(f"Activity Streak: {result['activity_summary']['current_activity_streak_days']} days")
        print(f"External Contributions: {result['repository_interactions']['external_repositories_count']}")
        print(f"Code Reviews: {result['collaboration_data']['pull_requests_reviewed']}")
    else:
        print(f"Error: {result['error']}")