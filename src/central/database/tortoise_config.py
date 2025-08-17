
TORTOISE_ORM = {
    "connections": {
        "default": {
            "engine": "tortoise.backends.asyncpg",
            "credentials": {
                "host": "db",
                "port": 5432,
                "user": "user",
                "password": "micr",
                "database": "scraped",
            },
        }
    },
    "apps": {
        "models": {
            "models": [
                "database.models"
            ],
            "default_connection": "default",
        }
    }
}
