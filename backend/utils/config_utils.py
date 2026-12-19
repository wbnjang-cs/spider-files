import json
from pathlib import Path
from fastapi import HTTPException
import os


MAIN_DIR = Path(os.environ["APPDATA"]) / "Spider Files"
MAIN_DIR.mkdir(exist_ok=True)

CONFIG_DIR = MAIN_DIR / "config"
CONFIG_DIR.mkdir(exist_ok=True)

CONFIG_PATH = CONFIG_DIR / "config.json"

def Create_Default_Config() -> dict:
    defaultSavePath = Path.home() / "Downloads"
    data = {
        "save path": str(defaultSavePath),
        "pairing enabled": True
    }
    with open(CONFIG_PATH, 'w') as f:
        json.dump(data, f, indent=4)
    return data

def InitializeConfig() -> dict:
    """
    Name: InitializeConfig

    Function description: 

        First the function verifies if the myDrive/config directory exists. If it doesn't, it is created

        Next the function verifies if config.json is inside the directory. 
        If not, it is created with a default save path (myDrive/default_uploads)

    Inputs: None

    Return:

        data : The dictionary that is the contents of the json file
     """

    #If config file doesn't exist inside myDrive/config directory, make a default config file
    if not CONFIG_PATH.exists():
        return Create_Default_Config()
        
    else:
        try:
            with open(CONFIG_PATH, "r") as configFile:
                data = json.load(configFile)
            if isinstance(data, dict):
                return data
            print("config is not a dict. overwriting with default")
        except json.JSONDecodeError:
            print("InitializeConfig: config file is corrupt, overwriting with default")
        
        return Create_Default_Config()
        

#End of InitializeConfig()=======================================================================================

_CONFIG_DATA = InitializeConfig()



def UpdateSavePath(savePath: Path) ->  None:
    """
    Name: UpdateSavePath

    Function description: 

        Will recieve a desired save path from user. If that save path exists,
        the config.json will be updated.
                
    Inputs:
        
        savePath:   A Path object that points to the directory the user wishes to save their
                    file backups. It is provided by the user.
    Return value: None

    Errors accounted for:

        1. savePath does not exist

        2. configPath is incorrect/config.json does not exist
    """
    global _CONFIG_DATA
    #If the path the user gave does not exist, raise an error
    if not savePath.exists() or not savePath.is_dir():
        print("UpdateSavePath : That path is not valid. Try again please.")
        raise HTTPException(status_code=404, detail="That directory does not exist. Try again please.")

    

    try:
        if not CONFIG_PATH.exists():
            _CONFIG_DATA = InitializeConfig()

        resolvedPath = str(savePath.resolve())
        newData = {**_CONFIG_DATA, "save path": resolvedPath}

        #Write to a temp file first so a failed write leaves config.json untouched
        tempPath = CONFIG_PATH.with_suffix(".tmp")
        with open(tempPath, 'w') as f:
            json.dump(newData, f, indent=4)
        os.replace(tempPath, CONFIG_PATH)

        _CONFIG_DATA = InitializeConfig()

    #If any part of writing to config file fails, raise an error
    except Exception as e:
        print(f"UpdateSavePath: failed to save path: {e}. Please restart the application")
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")

#End of CheckPathAndUpdate =========================================================================================================
    

    
def GetSavePath() -> Path:
    """
    Name: GetSavePath

    Function description:
        Will return the save path saved in the config.json folder
                
    Return value: 
        savePath: A Path that is the save path saved inside the config.json folder

    """
    savePath = Path(_CONFIG_DATA["save path"])

    if not savePath.is_dir():
        raise HTTPException(status_code=409, detail="Your save folder no longer exists. Please pick a different one.")
    
    return savePath
#End of GetSavePath ========================================================================================================================

def SetPairingEnabled(enabled: bool) -> None:
    """
    Name: SetPairingEnabled

    Function description:
        Updates the "pairing enabled" flag in config.json and in memory.

    Inputs:
        enabled: True to allow pairing requests, False to block them.

    Return value: None
    """
    global _CONFIG_DATA

    try:
        if not CONFIG_PATH.exists():
            _CONFIG_DATA = InitializeConfig()

        newData = {**_CONFIG_DATA, "pairing enabled": enabled}

        #Write to a temp file first so a failed write leaves config.json untouched
        tempPath = CONFIG_PATH.with_suffix(".tmp")
        with open(tempPath, 'w') as f:
            json.dump(newData, f, indent=4)
        os.replace(tempPath, CONFIG_PATH)

        _CONFIG_DATA = InitializeConfig()

    #If any part of writing to config file fails, raise an error
    except Exception as e:
        if not enabled:
            _CONFIG_DATA["pairing enabled"] = False
        print(f"SetPairingEnabled: failed to save: {e}. Please restart the application")
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")
#End of SetPairingEnabled ==================================================================================================

def GetPairingEnabled() -> bool:
    """
    Name: GetPairingEnabled

    Function description:
        Returns whether pairing requests are currently allowed.

    Return value:
        True if pairing is enabled, False if blocked.
    """
    return _CONFIG_DATA["pairing enabled"]
#End of GetPairingEnabled ==================================================================================================