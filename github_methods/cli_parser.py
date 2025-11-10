import argparse
from typing import Optional


def build_argument_parser() -> argparse.ArgumentParser:
    """Kreira CLI parser za GitHub issue analyzer"""
    parser = argparse.ArgumentParser(
        description="Analizira i prioritizira GitHub issues prema labelama",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Primjeri korištenja:
  python analyzer.py YOUR_GITHUB_TOKEN
  python analyzer.py YOUR_TOKEN --repos your-org/repo1 your-org/repo2
  python analyzer.py YOUR_TOKEN --issue-ids 42 123 456
  python analyzer.py YOUR_TOKEN --limit 20
        """
    )
    
    parser.add_argument(
        "github_token",
        metavar="TOKEN",
        help="GitHub Personal Access Token (read:repo scope potreban)"
    )
    
    parser.add_argument(
        "--repos",
        nargs="+",
        metavar="OWNER/REPO",
        help="Specifični repozitoriji za analizu (format: org/repo-name)"
    )
    
    parser.add_argument(
        "--issue-ids",
        nargs="+",
        type=int,
        metavar="ID",
        help="Eksplicitni issue brojevi za analizu"
    )
    
    parser.add_argument(
        "--limit",
        type=int,
        default=15,
        metavar="N",
        help="Broj top issues za prikaz (default: 15)"
    )
    
    parser.add_argument(
        "--output",
        choices=["console", "json", "csv"],
        default="console",
        help="Format izlaza (default: console)"
    )
    
    return parser


def validate_and_parse() -> argparse.Namespace:
    """Parse i validacija CLI argumenata"""
    parser = build_argument_parser()
    args = parser.parse_args()
    
    if args.limit < 1:
        parser.error("--limit mora biti pozitivan broj")
    
    return args
