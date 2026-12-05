
from database.mysql import check_mysql_connection
from database.redis import check_redis_connection


def main():
    print("Checking MySQL connection...")

    try:
        version = check_mysql_connection()
        print("MYSQL CONNECTED:", version)
    except Exception as error:
        print("MYSQL CONNECTION FAILED:", error)
        raise

    print("\nChecking Redis/Memurai connection...")

    try:
        result = check_redis_connection()
        print("REDIS CONNECTED:", result)
    except Exception as error:
        print("REDIS CONNECTION FAILED:", error)
        raise

    print("\nALL DATABASE CONNECTION TESTS PASSED!")


if __name__ == "__main__":
    main()
