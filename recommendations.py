from scanner import format_size


def build_recommendations(
    file_records,
    duplicate_groups,
    threshold_mib=100
):

    recommendations = []
    threshold = threshold_mib * 1024 * 1024

    for index, group in enumerate(
        duplicate_groups, start=1
    ):

        recommendations.append({
            "type": "Duplicate",
            "title": f"Review duplicate group {index}",
            "paths": group,
            "reason": (
                f"{len(group)} files have matching "
                "sizes and SHA-256 hashes. "
                "Review whether all copies are necessary."
            )
        })

    for path, size in file_records:

        if size >= threshold:

            recommendations.append({
                "type": "Large File",
                "title": "Review large file",
                "paths": [path],
                "reason": (
                    f"This file occupies {format_size(size)} "
                    f"and exceeds or meets your "
                    f"{threshold_mib} MiB threshold."
                )
            })

    return recommendations