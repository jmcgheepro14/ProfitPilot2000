from dataclasses import dataclass

@dataclass
class PositionResult:
    shares: int
    capital_required: float
    dollar_risk: float
    potential_profit: float
    reward_to_risk: float
    stop_distance: float
    target_distance: float


def calculate_position(account_size: float, risk_pct: float, entry: float, stop: float, target: float) -> PositionResult:
    if account_size <= 0 or risk_pct <= 0 or entry <= 0 or stop <= 0 or target <= 0:
        return PositionResult(0, 0, 0, 0, 0, 0, 0)

    stop_distance = abs(entry - stop)
    target_distance = abs(target - entry)
    if stop_distance == 0:
        return PositionResult(0, 0, 0, 0, 0, 0, target_distance)

    max_risk_dollars = account_size * (risk_pct / 100)
    shares = int(max_risk_dollars // stop_distance)
    capital_required = shares * entry
    dollar_risk = shares * stop_distance
    potential_profit = shares * target_distance
    reward_to_risk = target_distance / stop_distance if stop_distance else 0

    return PositionResult(
        shares=shares,
        capital_required=capital_required,
        dollar_risk=dollar_risk,
        potential_profit=potential_profit,
        reward_to_risk=reward_to_risk,
        stop_distance=stop_distance,
        target_distance=target_distance,
    )


def shares_needed_for_profit(goal_profit: float, entry: float, target: float) -> int:
    move = abs(target - entry)
    if goal_profit <= 0 or move <= 0:
        return 0
    return int((goal_profit / move) + 0.9999)


def profit_from_trade(shares: int, entry: float, exit_price: float, direction: str = "Long") -> float:
    if direction.lower() == "short":
        return shares * (entry - exit_price)
    return shares * (exit_price - entry)
