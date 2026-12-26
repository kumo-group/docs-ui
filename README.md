# @kumo-group/docs-ui

A shared documentation UI toolkit for Kumo applications, built on React, Next.js, and Fumadocs.

`@kumo-group/docs-ui` provides reusable UI components, documentation-specific MDX processing, search integration, client-side utilities, and shared styles for Kumo's documentation and web properties.

It complements Fumadocs rather than replacing it.

## Features

### UI Components

Reusable React components for documentation and web applications:

- UI primitives: buttons, badges, drawers, dropdown menus, popovers, tooltips, and scroll areas.
- Documentation UI: unified search, theme toggle, author avatars, post cards, and YouTube embeds.
- Navigation and branding: navigation glyphs, logo parade, brand textures, and footer badges.
- Integrations: Google Tag Manager, OpenAI Pixel, newsletter forms, and attribution persistence.

### MDX and Code Highlighting

Shared MDX and Shiki extensions:

- `rehypeCodeOptions`: preconfigured Fumadocs code highlighting options.
- `transformerShikiTokenClasses`: replaces repeated per-token inline styles with generated CSS classes.
- `transformerBoxDrawing`: improves alignment of box-drawing characters and CLI symbols.
- Prisma CLI output highlighting and semantic output colors.

The generated Shiki token stylesheet is maintained alongside its transformer and verified by tests.

### Search

Provides shared search UI and search utilities:

- Unified search dialog and trigger.
- Search across website, documentation, and blog content.
- Optional AI assistant handoff.
- Search result normalization and metadata handling.

### Client Utilities

Shared functionality for Kumo web applications:

- UTM parameter persistence and attribution.
- First-touch and last-touch source classification.
- Consent-aware analytics and tracking helpers.
- Experiment variant persistence.
- Newsletter subscription utilities.
- RSS, page content, structured data, and Open Graph helpers.

### Styles

The package provides several independently importable stylesheets:

| Import                                  | Purpose                                                                   |
| --------------------------------------- | ------------------------------------------------------------------------- |
| `@kumo-group/docs-ui/styles`            | Main styles, theme tokens, code highlighting, and documentation utilities |
| `@kumo-group/docs-ui/search.css`        | Unified search styling                                                    |
| `@kumo-group/docs-ui/eclipse.css`       | Eclipse-related component styling                                         |
| `@kumo-group/docs-ui/brand-texture.css` | Brand texture utilities                                                   |

## Installation

```bash
pnpm add @kumo-group/docs-ui
```

The package requires:

- Node.js `^22.18.0`, `^24.11.0`, or `>=26.0.0`
- React `^19.2.8`
- React DOM `^19.2.8`
- Next.js `^16.3.4`

Fumadocs, Eclipse UI, and other implementation dependencies are declared by the package.

## Usage

### Import Styles

Import the stylesheets from your application's global CSS entry point:

```css
@import "@kumo-group/docs-ui/styles";
@import "@kumo-group/docs-ui/search.css";
```

Import optional styles only when the corresponding components are used:

```css
@import "@kumo-group/docs-ui/eclipse.css";
@import "@kumo-group/docs-ui/brand-texture.css";
```

### Configure PostCSS

The package provides a reusable Tailwind CSS 4 PostCSS configuration:

```js
// postcss.config.mjs
export { default } from "@kumo-group/docs-ui/postcss.config";
```

### Use Components

Components are imported through package subpath exports:

```tsx
import { ThemeToggle } from "@kumo-group/docs-ui/components/theme-toggle";
import {
  UnifiedSearchProvider,
  UnifiedSearchTrigger,
} from "@kumo-group/docs-ui/components/unified-search";
```

Use the `next-themes` provider above `ThemeToggle` when enabling theme switching.

### Configure MDX Code Highlighting

Import the shared Fumadocs code highlighting configuration:

```ts
import { rehypeCodeOptions } from "@kumo-group/docs-ui/mdx/rehype-code-options";
```

Pass `rehypeCodeOptions` to the application's Fumadocs `rehypeCode` configuration.

This enables the shared Shiki transformers and CLI output handling without duplicating their implementation in each application.

### Import Utilities

Utilities, Hooks, data, and assets are also exposed through package subpaths:

```ts
import { cn } from "@kumo-group/docs-ui/lib/cn";
import { useScrollThreshold } from "@kumo-group/docs-ui/hooks/use-scroll-threshold";
```

## Package Exports

The package uses subpath exports rather than a single root entry point.

| Subpath             | Source                         |
| ------------------- | ------------------------------ |
| `postcss.config`    | `postcss.config.mjs`           |
| `lib/*`             | `src/lib/*`                    |
| `mdx/*`             | `src/mdx/*`                    |
| `hooks/*`           | `src/hooks/*`                  |
| `components/*`      | `src/components/*`             |
| `data/*`            | `src/data/*`                   |
| `styles`            | `src/styles/globals.css`       |
| `search.css`        | `src/styles/search.css`        |
| `eclipse.css`       | `src/styles/eclipse.css`       |
| `brand-texture.css` | `src/styles/brand-texture.css` |
| `assets/*`          | `src/assets/*`                 |

Import components and utilities directly from their corresponding subpaths.

## Development

Install dependencies:

```bash
pnpm install
```

Run tests:

```bash
pnpm test
```

Check TypeScript:

```bash
pnpm run types:check
```

Regenerate the Shiki token stylesheet:

```bash
pnpm run generate:shiki-tokens
```

Run the package checks:

```bash
pnpm run check
```

## Design Principles

- **Shared implementation:** Common documentation UI and utilities should live in this package rather than being duplicated across applications.
- **Explicit exports:** Public functionality is exposed through stable package subpaths.
- **Fumadocs integration:** Extend the existing documentation framework instead of reimplementing its functionality.
- **Independent styling:** Applications can import the styles they need.
- **Application ownership:** Site-specific configuration, content, and backend services remain in their respective applications.
- **Reusable infrastructure:** Keep application-specific behavior configurable where it makes sense, without introducing unnecessary abstraction.

## License

See the repository license.
