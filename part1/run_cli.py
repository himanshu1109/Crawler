# Usage: python run_cli.py <url>  — prints JSON to stdout

import json
import sys

from crawler import crawl_url


def main():
    if len(sys.argv) < 2:
        print("Usage: python run_cli.py <url>", file=sys.stderr)
        sys.exit(1)
    url = sys.argv[1].strip()
    result = crawl_url(url)
    print(json.dumps(result.to_dict(), indent=2))
    sys.exit(0 if result.success else 1)


if __name__ == "__main__":
    main()
