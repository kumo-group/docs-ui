import { rehypeCodeDefaultOptions, type RehypeCodeOptions } from "fumadocs-core/mdx-plugins";
import { transformerBoxDrawing } from "@kumo-group/docs-ui/mdx/box-drawing";
import { transformerShikiTokenClasses } from "@kumo-group/docs-ui/mdx/shiki-token-classes";
/*
 * The current Kumo mark (apps/docs/public/logo/mark.svg), for code blocks
 * in `prisma` files. fumadocs still ships the retired triangle from Simple
 * Icons for that language. Brand colours are kept: the mark is defined by its
 * three colour bands and collapses to a plain block in one colour. Its
 * clip-path and the two zero-area sliver paths are dropped, so the inline SVG
 * carries no ids that could collide when a page repeats it.
 */
/**
 * `rehypeCodeOptions` for every app whose global CSS imports
 * `@kumo-group/docs-ui/styles` — docs, blog, eclipse and handbook. It is the fumadocs defaults plus `transformerShikiTokenClasses` and
 * `transformerBoxDrawing` (see those modules for why).
 *
 * The defaults are respread by hand because `rehypeCode` merges the caller's
 * options over them shallowly: passing `transformers` alone would drop the four
 * notation transformers (line highlight, word highlight, diff, focus) that the
 * docs content relies on.
 *
 * `apps/site` is deliberately not on this: its changelog MDX colours tokens
 * from its own `globals.css`, which does not import this package's styles, so
 * it keeps Shiki's inline declarations.
 */
export const rehypeCodeOptions: RehypeCodeOptions = {
  ...rehypeCodeDefaultOptions,
  transformers: [
    ...(rehypeCodeDefaultOptions.transformers ?? []),
    transformerShikiTokenClasses(),
    transformerBoxDrawing(),
  ],
};

/**
 * The themes the token classes are generated from, read back off the fumadocs
 * defaults so the stylesheet generator and the pipeline cannot disagree.
 *
 * `defaultColor: false` is the mode the whole approach assumes: it is what
 * makes Shiki emit `--shiki-light` / `--shiki-dark` custom properties instead
 * of a resolved `color`. Under anything else the generated classes would be
 * declaring properties nothing reads, so both assumptions are asserted here
 * rather than left to be discovered as grey code on a page.
 */
export function resolveShikiThemes(): { light: string; dark: string } {
  const options: RehypeCodeOptions = rehypeCodeDefaultOptions;
  const themes = "themes" in options ? options.themes : undefined;
  const light = typeof themes?.light === "string" ? themes.light : undefined;
  const dark = typeof themes?.dark === "string" ? themes.dark : undefined;

  if (!light || !dark) {
    throw new Error(
      "fumadocs no longer defaults to a light/dark Shiki theme pair; " +
        "packages/ui/src/mdx/shiki-token-classes.ts needs revisiting.",
    );
  }
  if ("defaultColor" in options && options.defaultColor !== false) {
    throw new Error(
      `fumadocs no longer defaults to defaultColor: false (got ${String(options.defaultColor)}); ` +
        "packages/ui/src/mdx/shiki-token-classes.ts needs revisiting.",
    );
  }

  return { light, dark };
}
