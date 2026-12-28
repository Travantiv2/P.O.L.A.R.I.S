# Imports
import customtkinter

# Creates the main P.O.L.A.R.I.S window
def create_application():
    
    # Create the application window
    polaris = customtkinter.CTk()
    
    
    # Configure the window
    polaris.geometry("1000x650")
    polaris.title("P.O.L.A.R.I.S")
    polaris.configure(fg_color="black")
    # Return the window
    return polaris