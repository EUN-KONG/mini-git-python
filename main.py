import shlex
from collections import deque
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
        self.neighbors = {}  # 부모와 자식 양쪽으로 이동할 수 있는 연결 목록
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
        self.neighbors[key] = list(parents)
        for parent_key in parents:
            self.neighbors[parent_key].append(key)
        self.index_commit(item)
        return item

    def ancestors(self, key):
        """부모를 따라 깊이 우선 탐색하며 같은 조상은 한 번만 돌려준다."""
        stack = list(self.commits[key].parents)
        visited = set()
        while stack:
            current = stack.pop()
            if current not in visited:
                visited.add(current)
                item = self.commits[current]
                yield item
                stack.extend(item.parents)


    def search(self, query):
        """첫 단어의 색인에서 후보를 찾고 여러 단어는 연속된 구절로 확인한다."""
        # 작성자 이름은 대소문자와 공백까지 정확히 비교한다.
        if query.startswith("--author="):
            name = query.removeprefix("--author=")
            for key in self.authors.get(name, []):
                yield self.commits[key]
            return

        words = query.lower().split()
        for key in self.keywords.get(words[0], []):
            item = self.commits[key]
            if len(words) == 1 or f" {' '.join(words)} " in f" {' '.join(item.message.lower().split())} ":
                yield item


def shortest_path(graph, start, end):
    """도착점에서 너비 우선 탐색(BFS)으로 각 커밋까지의 거리를 구한다."""
    distance = {end: 0}
    queue = deque([end])
    while queue:
        current = queue.popleft()
        for neighbor in graph[current]:
            if neighbor not in distance:
                distance[neighbor] = distance[current] + 1
                queue.append(neighbor)

    if start not in distance:
        return "No path"

    # 거리가 한 칸 줄어드는 후보 중 사전순으로 가장 앞선 해시를 고른다.
    path = [start]
    while path[-1] != end:
        current = path[-1]
        candidates = (n for n in graph[current] if distance[n] == distance[current] - 1)
        path.append(min(candidates))
    return "->".join(path)


def merge_sort(items, key):
    """목록을 반씩 나누고, 정렬된 두 부분을 앞에서부터 합친다."""
    if len(items) < 2:
        return items
    mid = len(items) // 2
    left = merge_sort(items[:mid], key)
    right = merge_sort(items[mid:], key)
    result = []
    i = j = 0
    while i < len(left) and j < len(right):
        # 값이 같으면 왼쪽을 먼저 넣어 원래 순서를 유지한다.
        if key(left[i]) <= key(right[j]):
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    return result + left[i:] + right[j:]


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
            # 부모가 먼저 저장되므로 기본 입력 순서가 위상 순서다.
            items = list(repo.commits.values())
            if args == ["--sort-by=date"]:
                items = merge_sort(items, lambda item: item.timestamp)
            elif args == ["--sort-by=author"]:
                items = merge_sort(items, lambda item: item.author)
            elif args:
                print("Invalid args")
                continue
            show_commits(items)
        elif command == "path":
            if len(args) != 2:
                print("Invalid args")
            elif args[0] not in repo.commits:
                print("Unknown commit:", args[0])
            elif args[1] not in repo.commits:
                print("Unknown commit:", args[1])
            else:
                print(shortest_path(repo.neighbors, *args))
        elif command == "ancestors":
            if len(args) != 1:
                print("Invalid args")
            elif args[0] not in repo.commits:
                print("Unknown commit:", args[0])
            else:
                show_commits(repo.ancestors(args[0]))
        elif command == "search":
            if len(args) != 1 or not args[0].strip():
                print("Invalid args")
                continue
            query = args[0]
            if query.startswith("--") and not (query.startswith("--author=") and query[9:].strip()):
                print("Invalid args")
                continue
            results = list(repo.search(query))
            print(f"Found: {len(results)}")
            show_commits(results)
        else:
            print("Unknown command:", command)


if __name__ == "__main__":
    main()
