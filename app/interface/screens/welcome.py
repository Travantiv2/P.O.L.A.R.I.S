# Imports
import customtkinter

def create_welcome_screen(polaris):
    frame = customtkinter.CTkFrame(
        polaris,
        width=800,
        height=500
    )    
    label = customtkinter.CTkLabel(
        frame,
        text="Hello I am Polaris"     
    )
    frame.pack(fill="both", expand=True)
    label.pack(side="left", anchor="center")