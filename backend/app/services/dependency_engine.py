"""Dependency analysis engine: builds graph and detects blocked chains, cross-team deps."""

from collections import defaultdict

from sqlalchemy.orm import Session

from app.models.work_item import WorkItem, WorkItemLink


class DependencyEngine:
    def __init__(self, db: Session):
        self.db = db

    def build_graph(
        self,
        project: str | None = None,
        team: str | None = None,
    ) -> dict:
        # Fetch items
        query = self.db.query(WorkItem)
        if project:
            query = query.filter(WorkItem.project_key == project)
        if team:
            query = query.filter(WorkItem.team == team)
        items = {wi.jira_key: wi for wi in query.all()}

        # Fetch links
        all_keys = set(items.keys())
        links = self.db.query(WorkItemLink).filter(
            WorkItemLink.source_key.in_(all_keys) | WorkItemLink.target_key.in_(all_keys)
        ).all()

        nodes = []
        for wi in items.values():
            nodes.append({
                "key": wi.jira_key,
                "summary": wi.summary,
                "status": wi.status,
                "issue_type": wi.issue_type,
                "team": wi.team,
            })

        edges = []
        for link in links:
            edges.append({
                "source": link.source_key,
                "target": link.target_key,
                "link_type": link.link_type,
            })

        blocked_chains = self._find_blocked_chains(items, links)
        cross_team = self._find_cross_team_deps(items, links)
        orphaned = self._find_orphaned_deps(items, links)

        return {
            "nodes": nodes,
            "edges": edges,
            "blocked_chains": blocked_chains,
            "cross_team_deps": cross_team,
            "orphaned_deps": orphaned,
        }

    def _find_blocked_chains(
        self, items: dict[str, WorkItem], links: list[WorkItemLink]
    ) -> list[list[str]]:
        """Find chains of blocked items (A blocks B blocks C ...)."""
        blocks_graph: dict[str, list[str]] = defaultdict(list)
        for link in links:
            if link.link_type.lower() in ("blocks", "is blocked by"):
                if link.link_type.lower() == "blocks":
                    blocks_graph[link.source_key].append(link.target_key)
                else:
                    blocks_graph[link.target_key].append(link.source_key)

        chains: list[list[str]] = []
        visited: set[str] = set()

        for start_key in blocks_graph:
            if start_key in visited:
                continue
            chain = self._dfs_chain(start_key, blocks_graph, visited)
            if len(chain) > 1:
                chains.append(chain)

        return chains

    def _dfs_chain(
        self,
        node: str,
        graph: dict[str, list[str]],
        visited: set[str],
    ) -> list[str]:
        visited.add(node)
        chain = [node]
        for neighbor in graph.get(node, []):
            if neighbor not in visited:
                chain.extend(self._dfs_chain(neighbor, graph, visited))
        return chain

    def _find_cross_team_deps(
        self, items: dict[str, WorkItem], links: list[WorkItemLink]
    ) -> list[dict]:
        """Find dependencies that cross team boundaries."""
        cross: list[dict] = []
        for link in links:
            if link.link_type.lower() not in ("blocks", "depends on", "is blocked by"):
                continue
            src = items.get(link.source_key)
            tgt = items.get(link.target_key)
            if src and tgt and src.team and tgt.team and src.team != tgt.team:
                cross.append({
                    "source_key": link.source_key,
                    "source_team": src.team,
                    "target_key": link.target_key,
                    "target_team": tgt.team,
                    "link_type": link.link_type,
                })
        return cross

    def _find_orphaned_deps(
        self, items: dict[str, WorkItem], links: list[WorkItemLink]
    ) -> list[str]:
        """Find dependency targets that don't exist in our data."""
        known = set(items.keys())
        orphaned: set[str] = set()
        for link in links:
            if link.target_key not in known:
                orphaned.add(link.target_key)
            if link.source_key not in known:
                orphaned.add(link.source_key)
        return sorted(orphaned)
