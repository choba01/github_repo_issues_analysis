import json
from typing import List, Tuple, Optional
from dataclasses import dataclass
from urllib import response
from evaluator import IssueAgentEvaluator
from github import Github
from github.Issue import Issue
import numpy as np
from .config import (
    EFFORT_MAP, IMPORTANCE_MAP, SEVERITY_MAP, Constants,
)


@dataclass
class IssueScore:
    """Struktura za pohraniti issue s prioritetom"""
    issue: Issue
    priority: float
    severity_score: int
    importance_score: int
    effort_score: int
    llm_summary: str
    action_plan: List[str] 
    
    @property
    def display_title(self) -> str:
        return f"#{self.issue.number}: {self.issue.title[:60]}..."


class IssueAnalyzer:
    """Analizator GitHub issues s prioritizacijom"""
    
    def __init__(self, github_client: Github, llm):
        self.client = github_client
        self.llm = llm
        self.evaluator = IssueAgentEvaluator()

    def fetch_issues_from_repo(self, repo_path: str, limit: int,
                               specific_ids: Optional[List[int]] = None) -> List[Issue]:
        """Fetch issues from a repository"""
        repository = self.client.get_repo(repo_path)
        
        if specific_ids:
            return [repository.get_issue(issue_id) for issue_id in specific_ids]
        # Fetch all
        all_items = repository.get_issues(state="open")

        # Filter out PRs
        pure_issues = [item for item in all_items if not item.pull_request]

        return pure_issues[:limit]

    def calculate_priority(self, severity, importance, effort):
        "Issue is represented as 3d vector in a 3d priority space. Priority of a vector is represented as its norm."
        return np.linalg.norm(
            np.array([severity, importance, effort])
        )

    def get_top_comments(self, issue: Issue, top_n: int = 3) -> str:
        """
        Gets top N comments from an issue.
        
        Args:
            issue: GitHub Issue object
            top_n: Number of comments to retrieve (default: 3)

        Returns:
            Formatted string with comments or "No comments" if none exist
        """
        try:
            
            comments = list(issue.get_comments()[:top_n])
            if not comments:
                return "No comments"
            
            formatted_comments = []
            for comment in comments:
                
                comment_text = comment.body
                formatted_comments.append(
                    f"- {comment.user.login}: {comment_text}"
                )
            return_format = "\n".join(formatted_comments)
            #print(f"comments for issue #{issue.number}:\n{return_format}")
            return return_format
        except Exception as e:
            print(f"Error fetching comments for #{issue.number}: {e}")
            return "Comments unavailable"

    
    def generate_summary(self, issue: Issue) -> str:
        prompt = f"""Summarize this GitHub issue concisely:
        Title: {issue.title}
        Body: {issue.body}
        Comments: {self.get_top_comments(issue)}
        """
        response = self.llm.complete(prompt)
        if isinstance(response, str):
            return response.strip()
        elif hasattr(response, 'text'):  # Perplexity vraća CompletionResponse
            #print(f"LLM response type is {type(response)}, converting to string.")
            return response.text.strip()
        else:
            return str(response).strip()

    def generate_action_plan(self, issue: Issue, summary: str) -> List[str]:
        prompt = f"""Given this issue summary, provide step-by-step resolution plan:
        Summary: {summary}
        Labels: {issue.labels}
        Return STRICT JSON with this schema:
        {{
        "steps": [
            {{"id": 1, "title": "string", "detail": "string", "refs": [1,2]}},
            ...
        ],
        "references": [
            {{"id": 1, "title": "string", "url": "string"}},
            ...
        ]
        }}
        - Do not include any text outside JSON.
        - If you cite [n] in steps, ensure the same n exists in "references".
        """
        response = self.llm.complete(prompt)
        """ if hasattr(response, 'text'):  # Perplexity vraća CompletionResponse
            print(f"Action Plan response type is {type(response)}, converting to string.")
            return response.text.strip() """
        text = response.text if hasattr(response, 'text') else str(response)
        data = json.loads(text)
        references = {r["id"]: r for r in data.get("references", [])}
        #print(references)
        # Uzmi sve linije koje počinju s brojem
        steps = [line.strip() for line in text.split('\n') 
                if line.strip()]# and line.strip()[0].isdigit()
        
        return steps
    
    def analyze_single_issue(self, issue: Issue) -> Optional[IssueScore]:
        """Analysis of a single issue.
        Args:
            issue: GitHub Issue object                
        Returns:
            IssueScore object containig all relevent issue data.
        """
        # Preskoči pull requestove
        if issue.pull_request:
            print(f"Skipping pull request #{issue.number}: {issue.title}")
            return None
        
        label_names = [label.name for label in issue.labels]
        print(f"Following issue {issue.number}: {issue.title} has next labels: {label_names}")
        
        importance = next(
            filter(lambda x: x.startswith("Importance"), label_names), ""
        )
        importance_score = IMPORTANCE_MAP.get(importance, 1)
        severity = next(
            filter(lambda x: x.startswith("Severity"), label_names), ""
        )
        severity_score = SEVERITY_MAP.get(severity, 1)
        effort = next(
            filter(lambda x: x.startswith("Effort"), label_names), ""
        )
        effort_score = EFFORT_MAP.get(effort, 1)
        priority = self.calculate_priority(severity_score, importance_score, effort_score)  
        if "bug" in label_names:
            priority *= 1.5  # Increases bug's priority by 50% if labeled as bug
        # 2. LLM summary
        summary = self.generate_summary(issue)
        #print(f"Generated summary for issue #{issue.number}: {summary}")
        # 3. LLM action plan
        action_plan = self.generate_action_plan(issue, summary)
        #print(f"Generated action plan for issue #{issue.number}: {action_plan}")

        return IssueScore(
            issue=issue,
            priority=priority,
            severity_score=severity_score,
            importance_score=importance_score,
            effort_score=effort_score,
            llm_summary=summary,
            action_plan=action_plan
        )
        
        
    
    def process_repository(self, repo_path: str, limit: int,
                          specific_ids: Optional[List[int]] = None) -> List[IssueScore]:
        """Process a repository to analyze its issues."""
        print(f"Analyzing repository: {repo_path}")

        issues = self.fetch_issues_from_repo(repo_path, limit, specific_ids)
        print(issues)
        scored_issues = []
        
        for issue in issues:
            #print(f"Analyzing issue #{issue.number}: {issue.title}")
            score_result = self.analyze_single_issue(issue)
            if score_result:
                print(f"ISSUE #{issue.number} | S:{score_result.severity_score} "
                      f"I:{score_result.importance_score} E:{score_result.effort_score} "
                      f"→ P={score_result.priority:.2f}")
                print("Summary:", score_result.llm_summary)
                print("Action Plan:\n" + "\n".join(p for p in score_result.action_plan))

                scored_issues.append(score_result)
                evaluation_score = self.evaluator.evaluate_analysis(score_result.llm_summary, score_result.action_plan, score_result.priority,score_result.severity_score,score_result.importance_score, score_result.effort_score, issue)
                print(f"Evaluation Score for issue #{issue.number}: {evaluation_score.action_plan_quality}, {evaluation_score.summary_quality}, Overall: {evaluation_score.overall_score}, {evaluation_score.priority_correctness}")
        return scored_issues


def rank_by_priority(issues: List[IssueScore]) -> List[IssueScore]:
    """Sort issues by priority (high → low)"""
    return sorted(issues, key=lambda x: x.priority, reverse=True)

