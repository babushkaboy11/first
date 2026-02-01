import argparse
from pathlib import Path

from .config import ParserConfig, ProxyConfig, UserAgentMode
from .parser import InstagramParser, ParserInput


def load_usernames(paths: list[str]) -> list[str]:
    usernames: list[str] = []
    for path in paths:
        file_path = Path(path)
        usernames.extend(
            line.strip()
            for line in file_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        )
    return usernames


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Instagram parser scaffold")
    parser.add_argument("--input", required=True, nargs="+", help="Path(s) to usernames list")
    parser.add_argument("--output", required=True, help="Excel output path")
    parser.add_argument("--keywords", default="", help="Comma-separated keywords")
    parser.add_argument("--resume", action="store_true", help="Resume from state file")
    parser.add_argument("--state-file", default=".parser_state.json")
    parser.add_argument("--user-agent", choices=["mobile", "desktop"], default="mobile")
    parser.add_argument("--proxy-http", default=None)
    parser.add_argument("--proxy-https", default=None)
    parser.add_argument("--proxy-enabled", action="store_true")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    config = ParserConfig(
        user_agent_mode=UserAgentMode(args.user_agent),
        proxy=ProxyConfig(
            enabled=args.proxy_enabled,
            http=args.proxy_http,
            https=args.proxy_https,
        ),
        state_file=args.state_file,
        keywords=[kw.strip() for kw in args.keywords.split(",") if kw.strip()] or None,
    )

    parser_input = ParserInput(usernames=load_usernames(args.input))
    parser_instance = InstagramParser(config)
    parser_instance.parse(parser_input, output_path=args.output, resume=args.resume)


if __name__ == "__main__":
    main()
