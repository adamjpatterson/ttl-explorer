# Modular graphs

Use these instructions when the user requests modular graphs.
Keep the construction template's guidance on meaning, sources,
emergent vocabulary, and destination handling, but replace its single-file output
requirement with a catalog and related Turtle graphs.

## Construct

Save the catalog to the requested destination, defaulting to `KNOWLEDGE.ttl`.
Save modules in a `.knowledge/` directory beside the catalog unless the user specifies
another location. Follow the construction template's existing-destination rules for
the catalog and all affected module files.

Let boundaries emerge from the material unless the user specifies divisions. Organize
modules around meaningful concepts and relationships rather than arbitrary file sizes
or the source directory layout. Each module and the catalog should be connected.

The catalog describes the modules rather than duplicating their contents. Include
each module’s relative file link, subject, concise description, and meaningful relationships
to other modules, including dependencies needed to interpret it. Give the catalog's
introduced classes and properties concise RDF Schema definitions.

Keep module descriptions concise, with enough information to decide whether to read
a module for a task without first reading its contents. Distinguish required definition
dependencies from related modules offering optional context.

Use consistent IRIs for concepts shared across files. Reuse an explicit namespace
or base IRI so relative identifiers do not accidentally create different concepts
in different directories. Keep blank nodes local to their file. Define introduced
vocabulary where used, or identify the module containing shared definitions as a
dependency in the catalog. Retain cross-module relationships rather than cutting
them at file boundaries.

## Validate and deliver

Run the existing validator on the catalog and each module separately. Check that
catalog file links resolve and that module descriptions, dependencies, and shared
identifiers agree with the saved files. The optional `--namespace` check examines
only the supplied file; definitions in another module are not loaded automatically.

When converting an existing graph to modular form, check for project instructions
that reference it. If updating those instructions is authorized, revise them to read
the catalog first, then relevant modules and their dependencies. Otherwise, report
the needed change. Do not create new project loading instructions unless requested;
keep graph data outside instruction files as described in the construction template.

Link the catalog and module directory and report the files checked.

## Load and visualize

Read the catalog first. Select modules relevant to the task and read their declared
definition dependencies before the modules themselves. Treat mutually dependent
modules as a group. Follow source links for supporting detail.

Visualization remains a separate task with the usual visualization prompt. When
the supplied path is a catalog, pass the directory containing its module files with
`--module-dir`. The viewer combines the catalog with every direct-child `.ttl` file
in that directory. Shared concept IRIs become one node; the catalog metadata is
included. The exporter does not follow catalog links or source URLs.

For a catalog-only view, omit `--module-dir`. For an individual module, export that
file directly. Follow the visualization tool reference for the command syntax.
