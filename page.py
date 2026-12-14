import random
import streamlit as st

st.set_page_config(page_title="Tic-Tac-Toe", page_icon="❌", layout="centered")

st.markdown(
    """
    <style>
    div.stButton > button[kind="secondary"] {
        height: 100px;
        font-size: 36px !important;
        font-weight: bold;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

WIN_LINES = [
    (0, 1, 2), (3, 4, 5), (6, 7, 8),
    (0, 3, 6), (1, 4, 7), (2, 5, 8),
    (0, 4, 8), (2, 4, 6),
]

if "board" not in st.session_state:
    st.session_state.board = [""] * 9
if "turn" not in st.session_state:
    st.session_state.turn = "X"
if "scores" not in st.session_state:
    st.session_state.scores = {"X": 0, "O": 0, "Draws": 0}
if "game_over" not in st.session_state:
    st.session_state.game_over = False


def check_winner(board):
    for a, b, c in WIN_LINES:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]
    if "" not in board:
        return "Draw"
    return None


def get_bot_move(board):
    for idx in range(9):
        if board[idx] == "":
            board_copy = board.copy()
            board_copy[idx] = "O"
            if check_winner(board_copy) == "O":
                return idx

    for idx in range(9):
        if board[idx] == "":
            board_copy = board.copy()
            board_copy[idx] = "X"
            if check_winner(board_copy) == "X":
                return idx

    empty_cells = [i for i, cell in enumerate(board) if cell == ""]
    return random.choice(empty_cells) if empty_cells else None


def handle_end_of_turn(mode):
    result = check_winner(st.session_state.board)
    if result:
        st.session_state.game_over = True
        if result == "Draw":
            st.session_state.scores["Draws"] += 1
        else:
            st.session_state.scores[result] += 1
    else:
        st.session_state.turn = "O" if st.session_state.turn == "X" else "X"
        if mode == "Vs Bot" and st.session_state.turn == "O":
            bot_idx = get_bot_move(st.session_state.board)
            if bot_idx is not None:
                st.session_state.board[bot_idx] = "O"
                handle_end_of_turn("2 Players")


def make_move(idx, mode):
    if st.session_state.board[idx] == "" and not st.session_state.game_over:
        st.session_state.board[idx] = st.session_state.turn
        handle_end_of_turn(mode)


def reset_board():
    st.session_state.board = [""] * 9
    st.session_state.turn = "X"
    st.session_state.game_over = False


def reset_all():
    reset_board()
    st.session_state.scores = {"X": 0, "O": 0, "Draws": 0}


st.title("Tic-Tac-Toe")

game_mode = st.radio(
    "Game Mode:",
    ["Vs Bot", "2 Players"],
    horizontal=True,
    on_change=reset_board,
)

col1, col2, col3 = st.columns(3)
col1.metric("Player X", st.session_state.scores["X"])
col2.metric("Draws", st.session_state.scores["Draws"])
col3.metric("Player O (Bot)" if game_mode == "Vs Bot" else "Player O", st.session_state.scores["O"])

st.divider()

result = check_winner(st.session_state.board)
if result == "Draw":
    st.info("🤝 It's a draw!")
elif result:
    st.success(f"🎉 Player {result} wins!")
else:
    st.write(f"**Current Turn:** Player {st.session_state.turn}")

for row in range(3):
    cols = st.columns(3, gap="small")
    for col in range(3):
        idx = row * 3 + col
        cell = st.session_state.board[idx]
        label = cell if cell else " "
        disabled = cell != "" or st.session_state.game_over
        cols[col].button(
            label,
            key=f"cell_{idx}",
            use_container_width=True,
            disabled=disabled,
            on_click=make_move,
            args=(idx, game_mode),
        )

st.write("")

btn_col1, btn_col2 = st.columns(2)
btn_col1.button("Next Round", on_click=reset_board, type="primary", use_container_width=True)
btn_col2.button("Reset Scores", on_click=reset_all, use_container_width=True)
