from database import init_db, add_product, get_products_by_category

def seed():
    init_db()
    if get_products_by_category("strawberry"):
        print("Каталог уже заполнен — пропускаю.")
        return

    # ЦЕНА УКАЗАНА ЗА 1 ШТУКУ! 
    # (Если 150 за 10 шт, то пишем 15.0)
    add_product("strawberry", "Альбион",
                "Ремонтантный сорт, крупные ягоды. Цена указана за 1 шт. (продажа от 30 шт.)",
                4.0, 200, orderable=1)
    add_product("strawberry", "Альба",
                "Ранний сорт, очень сладкие ягоды. Цена за 1 шт. (продажа от 30 шт.)",
                4.0, 150, orderable=1)
    add_product("strawberry", "Клери",
                "Ранний сорт, устойчив к серой гнили. Цена за 1 шт. (продажа от 30 шт.)",
                5.0, 100, orderable=1)
    add_product("strawberry", "Азия",
                "Среднеранний сорт, крупные ягоды. Цена за 1 шт. (продажа от 30 шт.)",
                4.0, 80, orderable=1)

    print("Каталог заполнен.")

if __name__ == "__main__":
    seed()
