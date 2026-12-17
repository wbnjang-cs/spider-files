import sqlite3
from pathlib import Path
import os

MAIN_DIR = Path(os.environ["APPDATA"]) / "Spider Files"
MAIN_DIR.mkdir(exist_ok=True)

DB_DIR = MAIN_DIR / "db"
DB_DIR.mkdir(exist_ok=True)

FILES_DB_PATH = DB_DIR / "files.db"
TOKENS_DB_PATH = DB_DIR / "tokens.db"

def CleanDB():
    """
    Name: CleanDB

    Function description:
        Go through DB and remove files that nolonger exists.

    Inputs: None

    Return value: None
    """
    conn = sqlite3.connect(FILES_DB_PATH)
    c = conn.cursor()

    c.execute("SELECT fileLocation, fileName FROM files")
    rows = c.fetchall()

    for fileLocation, fileName in rows:
        fullPath = Path(fileLocation) / fileName
        if not fileLocation or not fullPath.exists():
            c.execute(
                "DELETE FROM files WHERE fileLocation = ? AND fileName = ?",
                (fileLocation, fileName)
            )

    conn.commit()
    conn.close()
#End of CleanDB ===============================================

FILES_COLUMNS = ["id", "fileLocation", "fileName", "fileHash"]   # the columns the table must have
FILES_DEFAULTS = {"fileLocation": "''"}                           # value for old rows when a table lacks that column

FILES_TABLE_SQL = """CREATE TABLE IF NOT EXISTS {name} (
        id INTEGER PRIMARY KEY,
        fileLocation TEXT NOT NULL,
        fileName TEXT NOT NULL,
        fileHash TEXT NOT NULL UNIQUE,
        UNIQUE (fileLocation, fileName)
        )"""


def Update_Files_Table(conn: sqlite3.Connection) -> None:
    row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='files'"
    ).fetchone()
    if row is None:
        return

    currentColumns = [r[1] for r in conn.execute("PRAGMA table_info(files)")]

    if set(currentColumns) == set(FILES_COLUMNS) and "UNIQUE (fileLocation, fileName)" in row[0]:
        return
    
    conn.create_function("parent_dir", 1, lambda p: str(Path(p).parent))
    
    selectParts = []
    for col in FILES_COLUMNS:
        if col in currentColumns:
            selectParts.append(col)
        elif col == "fileLocation" and "filePath" in currentColumns:
            selectParts.append("parent_dir(filePath)")
        elif col in FILES_DEFAULTS:
            selectParts.append(FILES_DEFAULTS[col])
        else:
            selectParts = None
            print(f"files table is missing '{col}' and it has no default, starting with an empty table")
            break

    try:
        conn.execute("BEGIN")
        conn.execute("DROP TABLE IF EXISTS files_new")
        conn.execute(FILES_TABLE_SQL.format(name="files_new"))
        if selectParts is not None:
            conn.execute(f"INSERT OR IGNORE INTO files_new ({', '.join(FILES_COLUMNS)}) "
                         f"SELECT {', '.join(selectParts)} FROM files")
        conn.execute("DROP TABLE files")
        conn.execute("ALTER TABLE files_new RENAME TO files")
        conn.commit()
    except Exception:
        conn.rollback()
        raise

def Initialize_Files_Database():
    """
    Name: Initialize_Files_Database

    Function description: 
        If database already exists at myDrive/db/"dbname.db", 
        return that directory. Else create db at that location and then return

    Inputs: None

    Return value: None
    """
    dbExists = FILES_DB_PATH.exists()
    conn = sqlite3.connect(FILES_DB_PATH)

    conn.execute(FILES_TABLE_SQL.format(name="files"))
    conn.commit()
    Update_Files_Table(conn)
    conn.close()

    if dbExists:
        CleanDB()
#End of Initialize_Database ========================================================================================================================================

Initialize_Files_Database()


#End of Initialize_Files_Database ========================================================================================================================================


def Initialize_Tokens_Database():
    """
    Name: Initialize_Tokens_Database

    Function description: 
        If database already exists at myDrive/db/tokens.db, 
        does nothing. Else creates it with the devices table.

    Inputs: None

    Return value: None
    """
    conn = sqlite3.connect(TOKENS_DB_PATH)
    c = conn.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS tokens (
            token TEXT PRIMARY KEY,
            pairedTime REAL NOT NULL,
            deviceName TEXT NOT NULL DEFAULT 'Unnamed device'
            )""")

    c.execute("PRAGMA table_info(tokens)")
    rows = c.fetchall()
    columnNames = [r[1] for r in rows]
    if "deviceName" not in columnNames:
        c.execute("ALTER TABLE tokens ADD COLUMN deviceName TEXT NOT NULL DEFAULT 'Unnamed device'")

    conn.commit()
    conn.close()
#End of Initialize_Devices_Database ========================================================================================================================================

Initialize_Tokens_Database()


def Add_File(fileLocation: str, fileName: str, fileHash: str) -> bool:
    """
    Name: Add_File

    Function description: 
        Will add a file to the database, storing its name and hashed contents.
        Because the fileHash column is unique, if there is a duplicate
        trying to be uploaded the program will return an error.

    Inputs: 
            dbPath: a path object that points to the db file

            fileName: a str that is the name of the file

            fileHash: a str that is the sha256 hash of the file's contents

    Return value: 
            True : The file was succesfully added to db because it's contents were unique

            False : The file could not be added to the db, either because it was a duplicate
                    or because there was an error
    """
    conn = None
    try:
        conn = sqlite3.connect(FILES_DB_PATH)
        c = conn.cursor()
        c.execute("""INSERT INTO files (fileLocation, fileName, fileHash) 
                    VALUES (?, ?, ?) """,
                    (fileLocation, fileName, fileHash))
    
        conn.commit()
        return True
    
    except sqlite3.IntegrityError:
        print("That file already exists in the destination folder")
        return False
    except Exception as e:
        print(f"Error in uploading file: {e}")
        return False
    finally:
        if conn:
            conn.close()
#End of Add_File =======================================================================================================================

def Remove_File(fileLocation: str, fileName: str) -> bool:
    """
    Name: Remove_File

    Function description:
        Deletes the row for one file from the files table.

    Inputs:
        fileLocation: a str of the folder the file was saved in

        fileName: a str that is the name of the file

    Return value:
        True : A row was deleted

        False : No matching row, or there was an error
    """
    conn = None
    try:
        conn = sqlite3.connect(FILES_DB_PATH)
        c = conn.execute(
            "DELETE FROM files WHERE fileLocation = ? AND fileName = ?",
            (fileLocation, fileName)
        )
        conn.commit()
        return c.rowcount == 1

    except Exception as e:
        print(f"Failed to remove file from database: {e}")
        return False

    finally:
        if conn:
            conn.close()


def Check_File_Name_Exists(fileName: str, fileLocation: str) -> bool:
    """
    Name: Check_File_Name_Exists

    Function description: 
        Will check the db to see if the fileName already exists

    Inputs: 
            fileName: a str that is the name of the file

            fileLocation: a str that is the path of the folder that the file will be stored in

    Return value: 
            True : The file already exists, or there was an error during the check

            False : The file doesn't already exist, it is new
    """
    
    conn = None
    try:
        conn = sqlite3.connect(FILES_DB_PATH)
        c = conn.cursor()
        c.execute("""SELECT 1 FROM files WHERE fileName=? AND fileLocation=?""",
                  (fileName, fileLocation))
        
        if c.fetchone() == None:
        
            return False
        else:
            return True
        
    except Exception as e:
        print(f"Failed to check database for duplicate: {e}")
        return True

    finally:
        if conn:
            conn.close()
#End of Check_File_Name_Exists =======================================================================================================================

def Add_Token(token: str, pairedTime: float) -> bool:

    conn = None
    try:
        conn = sqlite3.connect(TOKENS_DB_PATH)
        c = conn.cursor()
        c.execute("""INSERT INTO tokens (token, pairedTime)
                    VALUES (?, ?) """,
                    (token, pairedTime))
        conn.commit()
        return True
    except Exception as e:
        print(f"Error adding device: {e}")
        return False
    finally:
        if conn:
            conn.close()


def Is_Valid_Token(token: str) -> bool:
    if not token:
        return False

    conn = None
    try:
        conn = sqlite3.connect(TOKENS_DB_PATH)
        c = conn.cursor()
        c.execute("""SELECT 1 FROM tokens WHERE token=? """, (token,))
        return c.fetchone() is not None
    except Exception as e:
        print(f"Failed to check tokens table: {e}")
        return False
    finally:
        if conn:
            conn.close()

def Set_Name(token: str, deviceName: str) -> bool:
    if not token or not deviceName:
        return False
    conn = None
    try:
        conn = sqlite3.connect(TOKENS_DB_PATH)
        c = conn.cursor()
        c.execute("UPDATE tokens SET deviceName = ? WHERE token = ?", (deviceName, token))
        conn.commit()
        return c.rowcount == 1
    except Exception as e:
        print(f"Failed to set name: {e}")
        return False
    finally:
        if conn:
            conn.close()

def Get_Devices(current_token: str) -> list[dict]:
    """
    Name: Get_Devices

    Function description: 
        Will return all rows in the db,along with an extra column per row indicating which device matches the given token

    Inputs: 
            current_token : the token given by the user, indicating which device is the current device

    Return value: all rows in the db, along with an extra column per row indicating which device matches the given token
            
    """
    conn = None
    try:
        conn = sqlite3.connect(TOKENS_DB_PATH)
        cur = conn.cursor()
        rows = conn.execute(
            "SELECT rowid, deviceName, pairedTime, (token = ?) "
            "FROM tokens ORDER BY pairedTime DESC",
            (current_token,),
        ).fetchall()
        return [
            {
                "id": row[0],
                "deviceName": row[1],
                "pairedTime": row[2],
                "isCurrent": bool(row[3]),
            }
            for row in rows
        ]
    finally:
        if conn:
            conn.close()

def Delete_Devices(ids: list[int]):
    conn = None
    try:
        conn = sqlite3.connect(TOKENS_DB_PATH)
        ids = set(ids)
        c = conn.cursor()
        c.executemany(
            "DELETE FROM tokens WHERE rowid = ?",
            [(i,) for i in ids],
        )
        conn.commit()

        return c.rowcount
    finally:
        if conn:
            conn.close()
