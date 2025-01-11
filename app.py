import sqlite3

database = "watchlist.db"
con = sqlite3.connect(database)
cursor = con.cursor()

def main():
    print("\nChoose an option:")
    print("1. Create new user")
    print("2. Login")

    choice = input("Enter a number: ")

    
    if choice == '1':
        name = input("Enter your name: ")
        cursor.execute("INSERT INTO users (name) VALUES (?)", (name,))
        con.commit()

        cursor.execute("SELECT seq FROM sqlite_sequence WHERE name = 'users'")
        userID = cursor.fetchone()
        userID = userID[0]
        print(f"Your user id is {userID}")

    elif choice == '2':
        userID = int(input("Enter your user ID: "))
        cursor.execute("SELECT name FROM users WHERE user_id = ?", (userID,))
        print(f"Welcome {cursor.fetchone()[0]}")

    else:
        return

    while True:
        command = input(">").split()
        words = ' '.join(command[1:])

        try: 
            if command[0] == "exit":
                return
            
            elif command[0] == "list":
                if command[1] == "media":
                    list_media()
                elif command[1] == "lists":
                    list_list(userID)

            elif command[0] == "add":
                add_movie(userID, int(command[1]), int(command[2]))

            elif command[0] == "create":
                create(userID, words)

            elif command[0] == "view":
                view_list(command[1], userID)

            elif command[0] == "who":
                who(int(command[1]))

        except:
            pass

def list_media():
    cursor.execute("SELECT * FROM media")
    rows = cursor.fetchall()

    print("Media List:")
    for id, title, year, duration in rows:
        print(f"ID: {id} | Title: {title} | Release Year: {year} | Duration: {duration}")

def create(userID, listName):
    cursor.execute("INSERT INTO lists (list_name, user_id) VALUES (?, ?)", (listName, userID))
    con.commit()
    print("List created successfully")

def list_list(userID):
    cursor.execute("SELECT list_id, list_name FROM lists WHERE user_id = ?", (userID,))
    lists = cursor.fetchall()

    print("Here are your lists:")
    for listID, listName in lists:
        print(f"List ID: {listID} | List Name: {listName}")

def add_movie(userID, listID, mediaID):
    cursor.execute("SELECT 1 FROM lists WHERE list_id = ? AND user_id = ?", (listID, userID))
    ownership = cursor.fetchone()
    if ownership is None:
        print("You do not own this list or it does not exist.")
        return

    try: 
        cursor.execute("INSERT INTO watch_list_media (list_id, media_id) VALUES (?, ?)", (listID, mediaID))
        con.commit()
        print("Movie added successfully")
    except:
        pass

def view_list(listID, userID):
    cursor.execute("SELECT 1 FROM lists WHERE list_id = ? AND user_id = ?", (listID, userID))
    ownership = cursor.fetchone()

    if ownership is None:
        print("You do not own this list or it does not exist.")
        return

    cursor.execute("""
            SELECT media.title, media.release_year, media.duration
            FROM watch_list_media
            JOIN media ON watch_list_media.media_id = media.media_id
            WHERE watch_list_media.list_id = ? """, (listID,))
    movies = cursor.fetchall()

    if not movies:
        print("No movies found for this list.")
        return
    
    print(f"Movies in List ID {listID}:")
    for title, year, duration in movies:
        print(f"- {title} | Release Year: {year} | Duration: {duration}")

def who(media_id):
    try:
        cursor.execute("""
        SELECT actors.actor_name
        FROM actors
        JOIN media_actors ON actors.actor_id = media_actors.actor_id
        WHERE media_actors.media_id = ?;
        """, (media_id,))
        results = cursor.fetchall()

        print(f"Actors in the movie with ID {media_id}:")
        for row in results:
            print(f"- {row[0]}")

    
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    main()