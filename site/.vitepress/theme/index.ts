import DefaultTheme from 'vitepress/theme';
import type { Theme } from 'vitepress';
import { toRaw, watch } from 'vue';
import { createMiniSearchConfig } from '../search-tokenizer.mjs';
import './custom.css';

const theme: Theme = {
  extends: DefaultTheme,
  enhanceApp({ siteData }) {
    watch(
      siteData,
      (val) => {
        const raw = toRaw(val);
        const search = raw?.themeConfig?.search;
        if (search?.provider === 'local') {
          search.options = search.options || {};
          search.options.detailedView = true;
          search.options.miniSearch = createMiniSearchConfig();
        }
      },
      { immediate: true }
    );
  }
};

export default theme;
