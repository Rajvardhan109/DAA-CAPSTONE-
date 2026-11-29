"""Phase 2a - Parcel prioritisation: four hand-written sorts + comparison.
Chosen algorithm for the pipeline: MERGE SORT (stable, O(n log n) worst case)."""
import random


def default_key(p):
    # earliest deadline first -> higher priority first -> pid (makes ordering total)
    return (p.deadline, -p.priority, p.pid)


def insertion_sort(a, key=default_key):
    a = list(a)
    for i in range(1, len(a)):
        cur, k, j = a[i], key(a[i]), i - 1
        while j >= 0 and key(a[j]) > k:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = cur
    return a


def merge_sort(a, key=default_key):
    a = list(a)
    if len(a) <= 1:
        return a
    mid = len(a) // 2
    left, right = merge_sort(a[:mid], key), merge_sort(a[mid:], key)
    out, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if key(right[j]) < key(left[i]):
            out.append(right[j]); j += 1
        else:
            out.append(left[i]); i += 1
    out.extend(left[i:]); out.extend(right[j:])
    return out


def quick_sort(a, key=default_key):
    a = list(a)
    if len(a) <= 1:
        return a
    pivot = key(a[random.randrange(len(a))])
    less = [x for x in a if key(x) < pivot]
    same = [x for x in a if key(x) == pivot]
    more = [x for x in a if key(x) > pivot]
    return quick_sort(less, key) + same + quick_sort(more, key)


def heap_sort(a, key=default_key):
    a = list(a)

    def sift(i, n):
        while True:
            l, r, m = 2 * i + 1, 2 * i + 2, i
            if l < n and key(a[l]) > key(a[m]): m = l
            if r < n and key(a[r]) > key(a[m]): m = r
            if m == i: return
            a[i], a[m] = a[m], a[i]
            i = m

    n = len(a)
    for i in range(n // 2 - 1, -1, -1):
        sift(i, n)
    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        sift(0, end)
    return a


ALGORITHMS = {
    "insertion": insertion_sort,
    "merge": merge_sort,
    "quick": quick_sort,
    "heap": heap_sort,
}


def prioritise(parcels, algo="merge"):
    return ALGORITHMS[algo](parcels)
