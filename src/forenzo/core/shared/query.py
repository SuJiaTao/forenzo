from collections.abc import Collection, Mapping

from forenzo.core.shared.constants import BARE_FILTER_CATEGORY, FILTER_CATEGORY_SEPARATOR
from forenzo.core.shared.model import FilterQuery


def parse_filter_query(text: str, categories: Collection[str]) -> FilterQuery:
    query: FilterQuery = {}
    for term in text.lower().split():
        category, separator, value = term.partition(FILTER_CATEGORY_SEPARATOR)
        if not separator or category not in categories:
            category, value = BARE_FILTER_CATEGORY, term
        if value:
            query.setdefault(category, []).append(value)
    return query


def match_filter_query(query: FilterQuery, fields: Mapping[str, str]) -> bool:
    return all(any(word in fields.get(category, "") for word in words) for category, words in query.items())
