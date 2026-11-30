from affect_desire_engine import AffectStore, InlineAffect, background, protocol


def main() -> None:
    print("把下面这段作为稳定协议交给模型：\n")
    print(protocol())
    simulated_reply = "我确实有点想你了。⟦AD:e=yearning;f=closeness;w=想再聊一会儿⟧"
    parser = InlineAffect()
    visible = parser.feed(simulated_reply, final=True)
    with AffectStore("demo.sqlite3") as store:
        snapshot = store.apply("conversation-1", parser.event)
        print("\n用户看到：", visible)
        print("\n下一轮的一次性动态背景：\n", background(snapshot))


if __name__ == "__main__":
    main()

