# Update the graph

Proceed only after the user requests or approves the update. A request covers
the affected catalog and modules; do not ask again for each file.

Read the existing file, including its Headers. By default, review the current
material identified by `# Resource:` and `# Scope:`, including additions and removals
within that scope. Apply any qualifications in the request. Resolve relative resource
paths from the containing graph file. Ask for clarification only if the target cannot
be determined from the request or Headers.

Preserve the Headers; revise them when the user changes the resource or scope.
RDF parsing and serialization discard comments, so retain them explicitly when
using those tools. Apply the current [construction guidance](construction-template.md),
including source discovery, representation, and destination handling.

Revise affected concepts, relationships, and definitions; remove obsolete claims
and repair references to them. Preserve identifiers where meanings remain the same.
Allow the organization to evolve when the material warrants it. Preserve unrelated
content unless the requested change requires broader revision.

When the supplied path is a catalog, review its recorded resource and scope and
update affected modules as well as catalog entries. Follow existing catalog paths;
relocate modules only when requested. Read required definition dependencies. Check
cross-module references and update catalog descriptions, paths, and dependencies
when affected.
Follow [the modular instructions](modular-graphs.md) when changing between single
and modular organization.

Validate changed graphs using the skill's validation instructions. For modular
output, check catalog links and consistency with the affected modules. Link the
updated files and report the scope of the review, the changes made, and the checks
actually performed.
