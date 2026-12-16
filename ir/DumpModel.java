import org.omg.sysml.interactive.SysMLInteractive;
import org.omg.sysml.interactive.SysMLInteractiveResult;
import org.omg.sysml.lang.sysml.*;
import org.eclipse.xtext.validation.Issue;

import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

/**
 * 原型：把模型遍历成「元素清单」，验证 AST 可读性。
 * 用法: java DumpModel <model.sysml>
 */
public class DumpModel {

    static String shortType(Element e) {
        String s = e.getClass().getSimpleName();
        return s.replace("Impl", "");
    }

    static void walk(Element e, int depth, StringBuilder sb) {
        String qn = e.getQualifiedName();
        String doc = "";
        if (!e.getDocumentation().isEmpty()) {
            doc = e.getDocumentation().get(0).getBody().replaceAll("\\s+", " ").trim();
            if (doc.length() > 60) doc = doc.substring(0, 60) + "...";
        }
        if (qn != null && (qn.contains("::"))) {
            sb.append("  ".repeat(depth))
              .append(shortType(e)).append(" | ").append(qn);
            if (!doc.isEmpty()) sb.append("  // ").append(doc);
            sb.append("\n");
        }
        for (Element c : e.getOwnedElement()) {
            walk(c, depth + 1, sb);
        }
    }

    public static void main(String[] args) throws Exception {
        SysMLInteractive inst = SysMLInteractive.getInstance();
        inst.loadLibrary(System.getenv("SYSML_LIBRARIES"));

        String content = new String(Files.readAllBytes(Paths.get(args[0])), StandardCharsets.UTF_8);
        if (content.startsWith("\uFEFF")) content = content.substring(1);

        SysMLInteractiveResult res = inst.process(content, true);
        System.out.println("[VALIDATE] syntax=" + res.getSyntaxErrors().size()
                + " semantic=" + res.getSemanticErrors().size()
                + " warnings=" + res.getWarnings().size());
        for (Issue i : res.getSemanticErrors())
            System.out.println("[ERR] line " + i.getLineNumber() + " " + i.getMessage());

        Element root = inst.getRootElement();
        System.out.println("[ROOT] " + (root == null ? "null" : root.getQualifiedName()));

        StringBuilder sb = new StringBuilder();
        walk(root, 0, sb);
        System.out.println("---- ELEMENTS ----");
        System.out.print(sb);

        // 对每条需求，尝试用 kernel 的 show 拿表达式文本
        System.out.println("---- SHOW ----");
        for (String qn : new String[]{"RoomBooking::R1_Duration",
                                      "RoomBooking::R2_NoOverlap",
                                      "RoomBooking::R3_FieldOrder",
                                      "RoomBooking::R4_Release"}) {
            try {
                System.out.println("### " + qn);
                System.out.println(inst.show(qn));
            } catch (Throwable t) {
                System.out.println("  EX " + t);
            }
        }
        System.out.flush();
        System.exit(0);
    }
}
