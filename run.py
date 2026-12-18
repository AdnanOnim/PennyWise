from pennywise import create_app

app = create_app()

if __name__ == "__main__":
    # Local server only; use wsgi.py for production.
    app.run(debug=False, host="127.0.0.1")
