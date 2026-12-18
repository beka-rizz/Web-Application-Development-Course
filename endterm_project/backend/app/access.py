from app.errors import ApiError
from app.models import Category, Habit


async def owned_habit(session, user, habit_id, *, write):
    habit = await session.get(Habit, habit_id)
    if habit is None:
        raise ApiError(404, "Habit not found.")
    if habit.user_id != user.id:
        action = "change" if write else "view"
        raise ApiError(403, f"You do not have permission to {action} this habit.")
    return habit


async def owned_category(session, user, category_id, *, write):
    category = await session.get(Category, category_id)
    if category is None:
        raise ApiError(404, "Category not found.")
    if category.user_id != user.id:
        action = "change" if write else "view"
        raise ApiError(403, f"You do not have permission to {action} this category.")
    return category


async def assignable_category(session, user, category_id):
    if category_id is None:
        return None
    category = await session.get(Category, category_id)
    if category is None:
        raise ApiError(404, "Category not found.")
    if category.user_id != user.id:
        raise ApiError(403, "You do not have permission to use this category.")
    return category
