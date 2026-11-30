"""Guard each private character moderation callback with current permission."""


def review_with_permission(guard, moderator, content, denial):
    """Guard must raise on unavailable permission; only explicit True approves.

    A permission change during the callback prevents further processing.
    This cannot revoke data already transferred by a callback in progress.
    """
    guard()
    approved = moderator(content)
    guard()
    if approved is not True:
        raise PermissionError(denial)
    return True
