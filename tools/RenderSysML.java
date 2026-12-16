import org.omg.sysml.interactive.SysMLInteractive;
import org.omg.sysml.interactive.SysMLInteractiveResult;
import org.omg.sysml.interactive.VizResult;
import org.eclipse.xtext.validation.Issue;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.regex.*;

/**
 * 校验 + 渲染 SysML v2 模型。
 *
 * 用法:
 *   java RenderSysML <model.sysml> <outdir>                       # 渲染整包（默认）
 *   java RenderSysML <model.sysml> <outdir> "A::B,A::C,A::D"      # 把多个元素画在同一张图里
 *   java RenderSysML <model.sysml> <outdir> "A::B"                # 只画单个元素
 *
 * 关键点（踩坑记录）:
 *   1. 必须先 inst.loadLibrary(SYSML_LIBRARIES);
 *   2. 必须 process(content, true) 注册模型，否则 viz 找不到元素。
 */
public class RenderSysML {

    static final String[] VIEWS = {"TREE", "INTERCONNECTION"};

    static String read(Path p) throws Exception {
        String s = new String(Files.readAllBytes(p), StandardCharsets.UTF_8);
        if (!s.isEmpty() && s.charAt(0) == '\uFEFF') s = s.substring(1);
        return s;
    }

    static String pkgName(String content) {
        Matcher m = Pattern.compile("(?m)^\\s*package\\s+([A-Za-z_][A-Za-z0-9_]*)").matcher(content);
        return m.find() ? m.group(1) : null;
    }

    static void render(String tag, VizResult vr, Path outDir, String base) {
        if (vr == null) { System.out.println("[VIZ] " + tag + " -> null"); return; }
        String svg = vr.getSVG();
        int len = svg == null ? 0 : svg.length();
        System.out.println("[VIZ] " + tag + " kind=" + (vr.kind == null ? "null" : vr.kind)
                + " svgLen=" + len + (vr.hasException() ? "  EX=" + vr.formatException() : ""));
        try {
            if (len > 0)
                Files.write(outDir.resolve(base + "_" + tag + ".svg"), svg.getBytes(StandardCharsets.UTF_8));
        } catch (Exception e) {
            System.out.println("      write failed: " + e);
        }
    }

    public static void main(String[] args) throws Exception {
        long t0 = System.currentTimeMillis();
        String libDir = System.getenv("SYSML_LIBRARIES");
        SysMLInteractive inst = SysMLInteractive.getInstance();
        if (libDir != null && !libDir.isEmpty()) inst.loadLibrary(libDir);
        System.out.println("[LIB] loaded in " + (System.currentTimeMillis() - t0) + " ms");

        Path in = Paths.get(args[0]);
        Path outDir = Paths.get(args.length > 1 ? args[1] : ".");
        Files.createDirectories(outDir);
        String content = read(in);

        SysMLInteractiveResult res = inst.process(content, true);   // true：注册作用域
        System.out.println("[VALIDATE] syntax=" + res.getSyntaxErrors().size()
                + " semantic=" + res.getSemanticErrors().size()
                + " warnings=" + res.getWarnings().size()
                + " hasErrors=" + res.hasErrors());
        if (res.hasErrors()) {
            int n = 0;
            for (Issue i : res.getSemanticErrors()) {
                if (n++ >= 5) break;
                System.out.println("[SEMANTIC] line " + i.getLineNumber() + " " + i.getMessage());
            }
            System.out.flush();
            System.exit(0);
        }

        String base = in.getFileName().toString().replaceAll("\\.sysml$", "").replaceAll("^_", "");
        List<String> none = Collections.emptyList();

        if (args.length > 2 && !args[2].trim().isEmpty()) {
            List<String> elems = new ArrayList<>();
            for (String s : args[2].split(",")) if (!s.trim().isEmpty()) elems.add(s.trim());
            System.out.println("[TARGET] " + elems);
            for (String v : VIEWS) {
                try {
                    render("GROUP_" + v, inst.viz(elems, Collections.singletonList(v), none, none), outDir, base);
                } catch (Throwable t) { System.out.println("[VIZ] GROUP_" + v + " EX " + t); }
            }
        } else {
            String pkg = pkgName(content);
            List<String> targets = new ArrayList<>();
            if (pkg != null) {
                targets.add(pkg);
                targets.add(pkg + "::BookingService");
            }
            for (String el : targets) {
                for (String v : VIEWS) {
                    try {
                        render(el.replace("::", "_") + "_" + v,
                                inst.viz(Collections.singletonList(el), Collections.singletonList(v), none, none),
                                outDir, base);
                    } catch (Throwable t) { System.out.println("[VIZ] " + el + " " + v + " EX " + t); }
                }
            }
        }
        System.out.flush();
        System.exit(0);
    }
}
