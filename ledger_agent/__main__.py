import sys

from . import Agent, build_database


def main() -> None:
    agent = Agent(build_database())
    questions = [" ".join(sys.argv[1:])] if len(sys.argv) > 1 else iter(lambda: input("\nAsk> "), "")
    try:
        for question in questions:
            reply = agent.ask(question)
            print(f"[{reply.kind}] {reply.text}")
            if reply.definition:
                print(f"\nMeaning: {reply.definition}\n\n{reply.sql}\n{reply.params}")
    except (EOFError, KeyboardInterrupt):
        print()


if __name__ == "__main__":
    main()
