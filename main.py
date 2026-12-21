import shlex


def parse_command(line):
    """따옴표 안의 공백은 유지하고, 명령어만 소문자로 바꾼다."""
    parts = shlex.split(line)
    if not parts:
        return "", []
    return parts[0].lower(), parts[1:]


def main():
    """종료 명령이 들어올 때까지 한 줄씩 입력받는다."""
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
        else:
            print("Unknown command:", command)


if __name__ == "__main__":
    main()
