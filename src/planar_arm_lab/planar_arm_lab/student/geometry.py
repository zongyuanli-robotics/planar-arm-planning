
def computeCoordinate(start, length, angle):
    """Return the endpoint of one link; see the student README for conventions."""
    raise NotImplementedError("TODO: implement computeCoordinate")


def doesArmTipTouchGoals(armEnd, goals):
    """Return whether the arm tip touches any goal circle."""
    raise NotImplementedError("TODO: implement doesArmTipTouchGoals")


def doesArmTouchObjects(armPosDist, objects, isGoal=False):
    """Return whether a link segment touches any supplied circle."""
    raise NotImplementedError("TODO: implement doesArmTouchObjects")


def isArmWithinWindow(armPos, window):
    """Return whether all link centerlines are inside the workspace window."""
    raise NotImplementedError("TODO: implement isArmWithinWindow")
