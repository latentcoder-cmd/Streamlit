
import random
import streamlit as st
from supabase import create_client

# --------------------------------
# 1. PAGE CONFIGURATION
# --------------------------------

st.set_page_config(
    page_title="Tic-Tac-Toe",
    page_icon="❌",
    layout="centered"
)

# --------------------------------
# 2. SUPABASE CONNECTION
# --------------------------------

supabase = create_client(
    st.secrets["SUPABASE_URL"],
    st.secrets["SUPABASE_KEY"]
)

# --------------------------------
# 3. GAME DESIGN
# --------------------------------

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

# --------------------------------
# 4. SESSION STATE
# --------------------------------

if "board" not in st.session_state:
    st.session_state.board = [""] * 9

if "turn" not in st.session_state:
    st.session_state.turn = "X"

if "scores" not in st.session_state:
    st.session_state.scores = {
        "X": 0,
        "O": 0,
        "Draws": 0
    }

if "game_over" not in st.session_state:
    st.session_state.game_over = False

if "active_username" not in st.session_state:
    st.session_state.active_username = ""

if "round_recorded" not in st.session_state:
    st.session_state.round_recorded = False

if "db_save_error" not in st.session_state:
    st.session_state.db_save_error = ""


# --------------------------------
# 5. DATABASE FUNCTIONS
# --------------------------------

def load_or_create_player(username):

    response = (
        supabase.table("players")
        .select("*")
        .eq("username", username)
        .execute()
    )

    if response.data:
        return response.data[0]

    new_player = {
        "username": username,
        "wins": 0,
        "draws": 0,
        "losses": 0
    }

    try:
        supabase.table("players").insert(
            new_player
        ).execute()

    except Exception:
        # Check again in case another request
        # created this username simultaneously.
        response = (
            supabase.table("players")
            .select("*")
            .eq("username", username)
            .execute()
        )

        if response.data:
            return response.data[0]

        raise

    return new_player


def save_game_result():

    if st.session_state.round_recorded:
        return

    username = st.session_state.active_username
    result = check_winner(st.session_state.board)

    if not username or not result:
        return

    if result == "X":
        column = "wins"

    elif result == "O":
        column = "losses"

    else:
        column = "draws"

    try:
        # Get current database score
        response = (
            supabase.table("players")
            .select(column)
            .eq("username", username)
            .execute()
        )

        if not response.data:
            raise ValueError("Player not found in database.")

        current_score = response.data[0][column]

        # Increase the appropriate score
        updated_response = (
            supabase.table("players")
            .update({column: current_score + 1})
            .eq("username", username)
            .select("*")
            .execute()
        )

        if not updated_response.data:
            raise ValueError("Database did not confirm the score update.")

        # Mark this round as saved
        st.session_state.round_recorded = True
        st.session_state.db_save_error = ""

    except Exception as e:
        st.session_state.db_save_error = str(e)


# --------------------------------
# 6. WINNER DETECTION
# --------------------------------

def check_winner(board):

    for a, b, c in WIN_LINES:

        if board[a] and board[a] == board[b] == board[c]:
            return board[a]

    if "" not in board:
        return "Draw"

    return None


# --------------------------------
# 7. BOT LOGIC
# --------------------------------

def get_bot_move(board):

    # Try to win
    for idx in range(9):

        if board[idx] == "":

            board_copy = board.copy()
            board_copy[idx] = "O"

            if check_winner(board_copy) == "O":
                return idx

    # Block Player X
    for idx in range(9):

        if board[idx] == "":

            board_copy = board.copy()
            board_copy[idx] = "X"

            if check_winner(board_copy) == "X":
                return idx

    empty_cells = [
        i for i, cell in enumerate(board)
        if cell == ""
    ]

    return random.choice(empty_cells) if empty_cells else None


# --------------------------------
# 8. GAME RESULT HANDLING
# --------------------------------

def handle_end_of_turn(mode):

    result = check_winner(st.session_state.board)

    if result:

        st.session_state.game_over = True

        if result == "Draw":
            st.session_state.scores["Draws"] += 1

        else:
            st.session_state.scores[result] += 1

        # Save completed result to Supabase
        save_game_result()

    else:

        st.session_state.turn = (
            "O" if st.session_state.turn == "X" else "X"
        )

        if mode == "Vs Bot" and st.session_state.turn == "O":

            bot_idx = get_bot_move(st.session_state.board)

            if bot_idx is not None:

                st.session_state.board[bot_idx] = "O"

                handle_end_of_turn("2 Players")


# --------------------------------
# 9. PLAYER MOVE
# --------------------------------

def make_move(idx, mode):

    if (
        st.session_state.board[idx] == ""
        and not st.session_state.game_over
    ):

        st.session_state.board[idx] = st.session_state.turn

        handle_end_of_turn(mode)


# --------------------------------
# 10. RESET FUNCTIONS
# --------------------------------

def reset_board():

    st.session_state.board = [""] * 9
    st.session_state.turn = "X"
    st.session_state.game_over = False
    st.session_state.round_recorded = False
    st.session_state.db_save_error = ""


def reset_all():

    reset_board()

    st.session_state.scores = {
        "X": 0,
        "O": 0,
        "Draws": 0
    }


# --------------------------------
# 11. PLAYER PROFILE
# --------------------------------

st.subheader("Player Profile")

round_in_progress = (
    any(st.session_state.board)
    or st.session_state.game_over
)

with st.form("player_profile_form"):

    entered_username = st.text_input(
        "Enter your username",
        value=st.session_state.active_username,
        disabled=round_in_progress,
        max_chars=30
    )

    profile_submit = st.form_submit_button(
        "Load / Create Player",
        disabled=round_in_progress
    )


if profile_submit:

    username = entered_username.strip().lower()

    if not username:

        st.warning("Please enter a username.")

    else:

        try:

            load_or_create_player(username)

            st.session_state.active_username = username

            st.success("Player profile loaded successfully!")

        except Exception as e:

            st.error(f"Could not load player: {e}")


# --------------------------------
# 12. DISPLAY LIFETIME STATISTICS
# --------------------------------

profile_ready = False

if st.session_state.active_username:

    try:

        player_response = (
            supabase.table("players")
            .select("*")
            .eq(
                "username",
                st.session_state.active_username
            )
            .execute()
        )

        if player_response.data:

            player_data = player_response.data[0]
            profile_ready = True

            st.success(
                f"Welcome, {st.session_state.active_username}!"
            )

            st.subheader("Your Lifetime Statistics")

            col1, col2, col3 = st.columns(3)

            col1.metric("Wins", player_data["wins"])
            col2.metric("Draws", player_data["draws"])
            col3.metric("Losses", player_data["losses"])

        else:

            st.warning("Player profile not found. Please load it again.")

    except Exception as e:

        st.error(f"Database error: {e}")


if not profile_ready:

    st.info("Load or create a player profile before starting a game.")


# --------------------------------
# 13. GAME TITLE
# --------------------------------

st.title("Tic-Tac-Toe")

game_mode = st.radio(
    "Game Mode:",
    ["Vs Bot", "2 Players"],
    horizontal=True,
    on_change=reset_board,
)


# --------------------------------
# 14. LOCAL GAME SCORES
# --------------------------------

col1, col2, col3 = st.columns(3)

col1.metric(
    "Player X",
    st.session_state.scores["X"]
)

col2.metric(
    "Draws",
    st.session_state.scores["Draws"]
)

col3.metric(
    "Player O (Bot)" if game_mode == "Vs Bot" else "Player O",
    st.session_state.scores["O"]
)

st.divider()


# --------------------------------
# 15. GAME STATUS
# --------------------------------

result = check_winner(st.session_state.board)

if result == "Draw":

    st.info("🤝 It's a draw!")

elif result:

    if result == "X":
        st.success("🎉 Player X wins!")

    else:
        st.success("🎉 Player O wins!")

else:

    if profile_ready:
        st.write(
            f"**Current Turn:** Player {st.session_state.turn}"
        )


# --------------------------------
# 16. DATABASE SAVE STATUS
# --------------------------------

if st.session_state.db_save_error:

    st.error(
        "Your result could not be saved to the database."
    )

    with st.expander("View error details"):
        st.code(st.session_state.db_save_error)

    st.button(
        "Retry saving result",
        on_click=save_game_result
    )

elif st.session_state.game_over and st.session_state.round_recorded:

    st.success("Your game result has been saved to your profile!")


# --------------------------------
# 17. GAME BOARD
# --------------------------------

for row in range(3):

    cols = st.columns(3, gap="small")

    for col in range(3):

        idx = row * 3 + col

        cell = st.session_state.board[idx]

        label = cell if cell else " "

        disabled = (
            cell != ""
            or st.session_state.game_over
            or not profile_ready
        )

        cols[col].button(
            label,
            key=f"cell_{idx}",
            use_container_width=True,
            disabled=disabled,
            on_click=make_move,
            args=(idx, game_mode),
        )


st.write("")


# --------------------------------
# 18. GAME CONTROLS
# --------------------------------

btn_col1, btn_col2 = st.columns(2)

btn_col1.button(
    "Next Round",
    on_click=reset_board,
    type="primary",
    use_container_width=True,
    disabled=(
        not profile_ready
        or (
            st.session_state.game_over
            and not st.session_state.round_recorded
        )
    )
)

btn_col2.button(
    "Reset Session Scores",
    on_click=reset_all,
    use_container_width=True
)
