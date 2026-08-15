import datetime
from pathlib import Path
import pandas as pd
import streamlit as st

# 1. The Munros

#Reads CSV into a table. Path(__file__).parent means "the folder this script is in", so the app finds the CSV no matter where it is run from.
munros_table = pd.read_csv(Path(__file__).parent / "munros_all_282.csv")

#Turn table into a list of dictionaries, one dictionary per Munro, e.g {"name": "Ben Nevis", "lat": 56.79, "lon": -5.00, "height_m": 1345}
MUNROS = munros_table.to_dict("records")

#Build lookup to find details for a given hill
MUNRO_BY_NAME = {}
for munro in MUNROS:
    MUNRO_BY_NAME[munro["name"]] = munro

#Alphabetical list of every hill name for dropdown menu
MUNRO_NAMES = sorted(MUNRO_BY_NAME.keys())

# 2. The four reflection questions

PROMPTS = [
    ("companions", "Who were you with? (Please use a description rather than a real name, for example 'my sister' or 'an old school friend'.)"),
    ("moment", "A moment that stuck with you"),
    ("unseen", "Something the photos can't capture"),
    ("future", "What you'll want to remember about this day in a year"),
]

# 3. The session store

#Script is re-run any time user does anything, so anything that needs to be
#saved between interactions must be kept in st.session_state (streamlit's per-session memory). 

def get_entries():
    if "entries" not in st.session_state:
        st.session_state["entries"] = [] #start with an empty list if nothing saved yet
    return st.session_state["entries"]

# 4. Turning entries into copy-and-paste text

def format_entry(entry):
    lines = [f"Hill: {entry['hill']} ({entry['date']})"]

    for key, question in PROMPTS:
        answer = entry.get(key)  
        if answer:
            lines.append(f"{question}: {answer}")


    return "\n".join(lines) #join() glues list into one string. \n means each item gets its own line


def assemble_text(entries): #Turn all entries from session into one block of text
    blocks = []
    for entry in entries:
        blocks.append(format_entry(entry))
    return "\n\n".join(blocks) #empty line between entries
    

# 5. The three pages

def page_record():
    st.header("Record a Munro")
    st.write("Choose a Munro you've climbed. It can be a "
             "recent one or one from years ago.")

    chosen_name = st.selectbox("Which hill?", MUNRO_NAMES, index=None,
                               placeholder="Start typing to find a Munro")
    if not chosen_name:
        return #Ends function if no hill chosen yet

    hill = MUNRO_BY_NAME[chosen_name] #Look up chosen hill's details

    #Calendar picker
    date = st.date_input("When did you climb it?", value=None, 
                         min_value=datetime.date(1950, 1, 1),
                         max_value=datetime.date.today())

    #Small map of where the hill is
    #st.map needs a table with "lat" and "lon" columns, so need to make one containing just this hill
    st.map(pd.DataFrame({"lat": [hill["lat"]], "lon": [hill["lon"]]}), zoom=9)

    #Reflection questions
    #Answers collected into a dictionary so they can be saved together with the hill's details
    st.subheader("Looking back on the day")
    st.caption("Answer as many or as few as you like.")
    answers = {}
    for key, question in PROMPTS:
        #Every Streamlit text box needs its own unique "key" (an internal name)
        answers[key] = st.text_area(question, key="reflection_" + key,
                                    height=80)

    #Photo added but not saved
    photos = st.file_uploader("Add a photo (not saved)",
                              type=["jpg", "jpeg", "png"],
                              accept_multiple_files=True)
    if photos:
        for photo in photos:
            st.image(photo)

    #Summit height
    st.caption(f"For the record: {hill['height_m']} m summit.")

    #Save button. st.button is True only at the moment it is clicked
    if st.button("Save this munro"):
        if not date:
            st.warning("Add the date first.")
        elif not any(answers.values()):
            st.warning("Write at least one reflection before saving.")
        else: #Build new entry as dictionary
            new_entry = {
                "hill": hill["name"],
                "lat": hill["lat"],
                "lon": hill["lon"],
                "height_m": hill["height_m"],
                "date": date.isoformat(),  #The date as text, e.g. "2026-08-02"
            }
            #Add the four answers to the same dictionary
            for key in answers:
                new_entry[key] = answers[key]

            #Add finished entry to this session's list
            get_entries().append(new_entry)
            st.success("Saved for this session. See it under 'My munros' "
                       "(arrows in top-left if you're using a phone), or go "
                       "to 'Finish' when you're done.")


def page_my_munros():
    st.header("My munros")

    entries = get_entries()
    if not entries:
        st.write("No munros recorded yet this session. "
                 "Go to 'Record a munro' to start.")
        return

    st.write("Tap a hill to revisit the day.")

    #Lay tiles out in a grid, two columns wide. 1st, 3rd, 5th etc go in left, 2nd, 4th, 6th etc in right
   
    left_column, right_column = st.columns(2)

    #enumerate() counts as it loops: entry_number is 0, 1, 2, etc is used to alternate columns and to give each button a unique key
    for entry_number, entry in enumerate(entries):
        if entry_number % 2 == 0:  
            column = left_column
        else:
            column = right_column

        #Clicking tile remembers which entry to show below. Key is needed so Streamlit can tell the buttons apart
        if column.button(f"{entry['hill']}\n\n{entry['date']}",
                         key=f"tile_{entry_number}",
                         use_container_width=True):
            st.session_state["selected_entry"] = entry_number

    #Has a tile been clicked?
    selected = st.session_state.get("selected_entry")
    if selected is None:
        return  #nothing chosen yet, so show only the grid of tiles
    if selected >= len(entries):
        return  #safety check: remembered number no longer matches an entry

    entry = entries[selected]

    #Show chosen day in full
    st.divider()
    st.subheader(entry["hill"])
    st.caption(entry["date"])
    st.map(pd.DataFrame({"lat": [entry["lat"]], "lon": [entry["lon"]]}),
           zoom=9)

    for key, question in PROMPTS:
        if entry.get(key):  #only show questions that were answered
            st.markdown(f"**{question}**")
            st.write(entry[key])

    st.caption(f"For the record: {entry['height_m']} m summit.")


def page_finish(): #gather everything written into one block of text for participant to copy
    st.header("Finish")

    entries = get_entries()
    if not entries:
        st.write("Record at least one munro first, then come back here.")
        return

    st.write("Almost done. Copy your reflections below, then go back to the "
             "questionnaire tab you came from and paste them in when asked. "
             "The questionnaire is where your answers are kept, so this is important!")

    #st.code shows text in a box with a copy icon in its top-right corner.
    st.code(assemble_text(entries), language=None)

    st.caption("Copy the text above (the icon in its top-right corner), then "
               "switch back to your questionnaire tab to paste it in.")


# 6. Main - the starting point

def main():
    st.set_page_config(page_title="Munro Memoir")
    st.title("Munro Memoir")
    st.sidebar.caption("Your reflections stay in your browser until you copy "
                       "them into the questionnaire. Nothing is saved here.")

    #The sidebar menu. Whichever option is picked, run that page's function
    page = st.sidebar.radio("Go to", ["Record a munro", "My munros", "Finish"])
    if page == "Record a munro":
        page_record()
    elif page == "My munros":
        page_my_munros()
    else:
        page_finish()


if __name__ == "__main__": #This line means: only start the app when the script is run directly
    main()
