import shlex
from dataclasses import dataclass
from datetime import datetime
from itertools import count

# INIT을 다시 실행해도 프로그램을 종료할 때까지 번호는 계속 증가한다.
commit_ids = count(1)


@dataclass(frozen=True)
class Commit:
    """커밋 하나의 정보와 부모 커밋의 해시를 저장한다."""

    hash: str
    message: str
    author: str
    timestamp: datetime
    parents: tuple[str, ...]


class Repository:
    """Mini Git 저장소의 사용자와 브랜치 정보를 메모리에 보관한다."""

    def __init__(self, user):
        self.user = user
        self.head = "main"  # HEAD는 현재 작업 중인 브랜치 이름이다.
        self.branches = {"main": None}  # 아직 가리킬 커밋이 없다.

        self.commits = {}  # 해시로 커밋을 바로 찾는다.
        self.keywords = {}
        self.authors = {}

    def index_commit(self, commit):
        """같은 단어가 반복되어도 커밋 하나당 한 번만 등록한다."""
        for word in set(commit.message.lower().split()):
            self.keywords.setdefault(word, []).append(commit.hash)
        self.authors.setdefault(commit.author, []).append(commit.hash)

    def commit(self, message):
        """현재 브랜치의 마지막 커밋을 부모로 연결하고 브랜치를 옮긴다."""
        parent = self.branches[self.head]
        parents = (parent,) if parent else ()
        key = f"{next(commit_ids):06x}"
        item = Commit(key, message, self.user, datetime.now(), parents)
        self.commits[key] = item
        self.branches[self.head] = key
        self.index_commit(item)
        return item


def show_commits(items):
    """로그와 검색 결과를 같은 형식으로 보여 준다."""
    for item in items:
        print(f"commit {item.hash} ({item.author}, {item.timestamp})")
        print(item.message)


def parse_command(line):
    """따옴표 안의 공백은 유지하고, 명령어만 소문자로 바꾼다."""
    parts = shlex.split(line)
    if not parts:
        return "", []
    return parts[0].lower(), parts[1:]


def main():
    """종료 명령이 들어올 때까지 한 줄씩 입력받는다."""
    repo = None  # INIT을 입력하기 전에는 저장소가 없다.
    while True:
        try:
            command, args = parse_command(input("mini-git> "))
        except EOFError:
            # 더 이상 읽을 입력이 없으면 종료한다.
            break
        except ValueError:
            # 따옴표가 닫히지 않아도 다시 입력할 수 있다.
            print("Invalid args")
            continue

        if not command:
            continue
        if command in ("exit", "quit"):
            if not args:
                break
            print("Invalid args")
        elif command == "init":
            if len(args) != 1 or not args[0].strip():
                print("Invalid args")
                continue
            repo = Repository(args[0])
            print("Initialized repository.")
            print("Current branch:", repo.head)
            print("Current user:", repo.user)
        elif repo is None:
            print("Run INIT first")
        elif command == "branch":
            if len(args) != 1 or not args[0].strip():
                print("Invalid args")
            elif args[0] in repo.branches:
                print("Branch already exists:", args[0])
            else:
                # 새 브랜치도 현재 브랜치와 같은 커밋을 가리킨다.
                repo.branches[args[0]] = repo.branches[repo.head]
                print("Created branch:", args[0])
        elif command == "switch":
            if len(args) != 1 or not args[0].strip():
                print("Invalid args")
            elif args[0] not in repo.branches:
                print("Unknown branch:", args[0])
            else:
                # HEAD를 옮기면 이후 작업은 선택한 브랜치에서 진행된다.
                repo.head = args[0]
                print("Switched to branch:", repo.head)
        elif command == "commit":
            if len(args) != 1 or not args[0].strip():
                print("Invalid args")
                continue
            item = repo.commit(args[0])
            print(f"[{repo.head} {item.hash}] {item.message}")
        elif command == "log":
            if args:
                print("Invalid args")
                continue
            # 부모는 자식보다 먼저 저장되므로 딕셔너리의 입력 순서가 위상 순서다.
            show_commits(repo.commits.values())
        else:
            print("Unknown command:", command)


if __name__ == "__main__":
    main()
