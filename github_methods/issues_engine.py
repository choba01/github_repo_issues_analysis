from llama_index.core.tools import FunctionTool
import os
from dotenv import load_dotenv
from github import Github

from github_methods import  IssueAnalyzer
from github_methods.issue_analyzer import rank_by_priority

def make_run_analysis(llm):
    def run_analysis(repos: str, limit: int, issue_ids: str = None) -> str:
        """
        Main analysis function. Providing a llm parameter is done via closure syntax.
        
        Args:
            repos: Repository in the format 'owner/repo' (e.g., 'memgraph/memgraph')
            limit: Number of issues to analyze (e.g., 5, 10, 3)
            issue_ids: Comma-separated issue numbers if specified
        
        Returns:
            Formatted string with analysis
        """
        load_dotenv()
        token = os.getenv("GITHUB_TOKEN")
        
        if not token:
            return " GITHUB_TOKEN not set!"
        
        gh_client = Github(token)
        analyzer = IssueAnalyzer(gh_client, llm)
        
        repos_to_scan = [repo.strip() for repo in repos.split(",")]
        specific_ids = [int(x.strip()) for x in issue_ids.split(",")] if issue_ids else None
        
        all_scored_issues = []
        
        for repo in repos_to_scan:
            try:
                scored = analyzer.process_repository(repo, limit, specific_ids)
                all_scored_issues.extend(scored)
            except Exception as e:
                return f"Error analyzing {repo}: {e}"
        
        if all_scored_issues:
            ranked = rank_by_priority(all_scored_issues)
            result_lines = [f"GitHub Issues Analysis\n" + "="*70]

            for idx, scored in enumerate(ranked[:limit], 1):
                result_lines.append(f"\n{idx}. #{scored.issue.number}: {scored.issue.title}")
                result_lines.append(f"   Priority: {scored.priority:.2f} | Severity: {scored.severity_score} | Importance: {scored.importance_score}")
                result_lines.append(f"   {scored.issue.html_url}\n")
            
            return "\n".join(result_lines)
        else:
            return "No issues found."
    return run_analysis

def create_issues_tool(llm):  # Accept llm
    run_analysis = make_run_analysis(llm)  # Pass it
    return FunctionTool.from_defaults(
        fn=run_analysis,
        name="issues_engine",
        description=(
            "Analyzes GitHub issues with LLM-powered summaries and action plans. "
            "MUST extract from prompt: "
            "- 'repos': Repository name ('owner/repo' format, e.g., 'memgraph/memgraph') "
            "- 'limit': Number of issues ('top 5', '3 issues', 'first 10') - ignore limits if not specified "
            "- 'issue_ids' (optional): Specific issue numbers ('123,456') "
        ),
    )

""" issues_engine = FunctionTool.from_defaults(
    fn=run_analysis,
    name="issues_engine",
    description=(
        "Analyzes GitHub issues. "
        "MUST extract from prompt: "
        "- 'repos': Repository name ('owner/repo' format, e.g., 'memgraph/memgraph') "
        "- 'limit': Number of issues ('top 5', '3 issues', 'first 10') "
        "- 'issue_ids' (optional): Specific issue numbers ('123,456') "
    ),
) """
