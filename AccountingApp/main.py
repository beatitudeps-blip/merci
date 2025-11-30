import sys
import os

# Ensure the current directory is in path for imports to work if run directly
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from ui import MainApp

def main():
    app = MainApp()
    app.mainloop()

if __name__ == "__main__":
    main()
